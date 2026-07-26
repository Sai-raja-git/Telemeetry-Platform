#include "telemetry_client.hpp"

#include <curl/curl.h>
#include <chrono>
#include <thread>
#include <sstream>
#include <iostream>

// Escapes characters that would otherwise break the JSON string literal
// (quotes, backslashes, control characters). device_id is user-controlled
// (comes from a CLI arg), so this isn't just defensive -- an unescaped
// quote in it would produce invalid JSON and the backend would reject
// every request with a 422.
static std::string json_escape(const std::string& input) {
    std::string out;
    out.reserve(input.size());
    for (char c : input) {
        switch (c) {
            case '"':  out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n";  break;
            case '\t': out += "\\t";  break;
            default:   out += c;      break;
        }
    }
    return out;
}

std::string to_json(const TelemetryReading& reading) {
    // Small enough payload that hand-rolled JSON is fine here; a real
    // production client would use a library like nlohmann/json, but
    // that's an extra dependency not worth it for four fields.
    std::ostringstream out;
    out << "{"
        << "\"device_id\":\"" << json_escape(reading.device_id) << "\","
        << "\"temperature_c\":" << reading.temperature_c << ","
        << "\"cpu_percent\":" << reading.cpu_percent << ","
        << "\"battery_percent\":" << reading.battery_percent
        << "}";
    return out.str();
}

TelemetryClient::TelemetryClient(std::string base_url, int max_retries, int backoff_ms)
    : base_url_(std::move(base_url)), max_retries_(max_retries), backoff_ms_(backoff_ms) {}

// libcurl needs a callback to consume the response body; we don't need
// the body's contents, just to accept the bytes so curl doesn't error out.
static size_t discard_response(void* contents, size_t size, size_t nmemb, void* userp) {
    (void)contents;
    (void)userp;
    return size * nmemb;
}

SendResult TelemetryClient::send_once(const TelemetryReading& reading) const {
    CURL* curl = curl_easy_init();
    if (!curl) {
        return SendResult{false, 0, "curl_easy_init failed"};
    }

    std::string url = base_url_ + "/telemetry";
    std::string body = to_json(reading);

    struct curl_slist* headers = nullptr;
    headers = curl_slist_append(headers, "Content-Type: application/json");

    curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, body.c_str());
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, discard_response);
    curl_easy_setopt(curl, CURLOPT_TIMEOUT, 5L); // don't hang forever on a dead connection
    curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 3L);

    CURLcode res = curl_easy_perform(curl);

    SendResult result{false, 0, ""};

    if (res != CURLE_OK) {
        result.error_message = curl_easy_strerror(res);
    } else {
        long status = 0;
        curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &status);
        result.http_status = status;
        result.success = (status >= 200 && status < 300);
        if (!result.success) {
            result.error_message = "Server returned HTTP " + std::to_string(status);
        }
    }

    curl_slist_free_all(headers);
    curl_easy_cleanup(curl);
    return result;
}

SendResult TelemetryClient::send(const TelemetryReading& reading) const {
    int attempt = 0;
    int delay = backoff_ms_;
    SendResult result{false, 0, "never attempted"};

    while (attempt <= max_retries_) {
        result = send_once(reading);
        if (result.success) {
            return result;
        }

        std::cerr << "[telemetry_client] attempt " << (attempt + 1)
                  << " failed: " << result.error_message << std::endl;

        attempt++;
        if (attempt > max_retries_) {
            break;
        }

        std::this_thread::sleep_for(std::chrono::milliseconds(delay));
        delay *= 2; // exponential backoff
    }

    return result;
}
