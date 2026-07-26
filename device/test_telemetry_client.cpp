// Minimal hand-rolled test runner -- deliberately not pulling in a
// framework like Catch2/GTest for a handful of assertions on pure
// functions. If the device client grows, switch to Catch2 (single
// header, easy to add) rather than expanding this by hand.
#include "telemetry_client.hpp"

#include <iostream>
#include <cassert>
#include <string>

int tests_run = 0;
int tests_failed = 0;

#define CHECK(cond) do { \
    tests_run++; \
    if (!(cond)) { \
        tests_failed++; \
        std::cerr << "FAILED: " << #cond << " (line " << __LINE__ << ")" << std::endl; \
    } \
} while (0)

void test_to_json_includes_all_fields() {
    TelemetryReading reading{"device-42", 23.5, 12.0, 88.0};
    std::string json = to_json(reading);

    CHECK(json.find("\"device_id\":\"device-42\"") != std::string::npos);
    CHECK(json.find("\"temperature_c\":23.5") != std::string::npos);
    CHECK(json.find("\"cpu_percent\":12") != std::string::npos);
    CHECK(json.find("\"battery_percent\":88") != std::string::npos);
}

void test_to_json_is_valid_looking_object() {
    TelemetryReading reading{"d1", 1.0, 2.0, 3.0};
    std::string json = to_json(reading);
    CHECK(json.front() == '{');
    CHECK(json.back() == '}');
}

void test_to_json_escapes_special_characters_in_device_id() {
    // Regression test: an unescaped quote here used to produce invalid
    // JSON and get every request rejected with a 422 from the backend.
    TelemetryReading reading{"device-\"weird\"-\\name", 1.0, 2.0, 3.0};
    std::string json = to_json(reading);

    CHECK(json.find("\\\"weird\\\"") != std::string::npos);
    CHECK(json.find("\\\\name") != std::string::npos);
    // A naive scan for unescaped quotes: every '"' must be either a
    // structural delimiter or preceded by a backslash.
    int unescaped_quotes = 0;
    for (size_t i = 0; i < json.size(); ++i) {
        if (json[i] == '"' && (i == 0 || json[i - 1] != '\\')) {
            unescaped_quotes++;
        }
    }
    // Structural quotes: 4 keys x 2 + device_id's value delimiters (2) = 10.
    CHECK(unescaped_quotes == 10);
}

void test_client_reports_failure_when_server_unreachable() {
    // Port 1 should have nothing listening; this exercises the retry
    // path without needing a real server or mocking framework.
    TelemetryClient client("http://localhost:1", /*max_retries=*/1, /*backoff_ms=*/10);
    TelemetryReading reading{"device-1", 20.0, 10.0, 90.0};

    SendResult result = client.send(reading);

    CHECK(result.success == false);
    CHECK(result.error_message.empty() == false);
}

int main() {
    test_to_json_includes_all_fields();
    test_to_json_is_valid_looking_object();
    test_to_json_escapes_special_characters_in_device_id();
    test_client_reports_failure_when_server_unreachable();

    std::cout << tests_run - tests_failed << "/" << tests_run << " tests passed" << std::endl;
    return tests_failed == 0 ? 0 : 1;
}
