#include "telemetry_client.hpp"

#include <iostream>
#include <random>
#include <chrono>
#include <thread>
#include <cstdlib>
#include <string>

// Generates plausible-looking sensor data with occasional out-of-range
// values so the backend's alert rules actually have something to fire on
// during a demo run.
class ReadingSimulator {
public:
    explicit ReadingSimulator(std::string device_id)
        : device_id_(std::move(device_id)), rng_(std::random_device{}()) {}

    TelemetryReading next() {
        std::uniform_real_distribution<double> temp_dist(18.0, 30.0);
        std::uniform_real_distribution<double> cpu_dist(5.0, 60.0);
        std::uniform_real_distribution<double> battery_dist(20.0, 100.0);
        std::uniform_int_distribution<int> spike_chance(1, 10);

        double temperature = temp_dist(rng_);
        double cpu = cpu_dist(rng_);
        double battery = battery_dist(rng_);

        // ~1 in 10 readings simulates an anomaly, to exercise the alert rules.
        if (spike_chance(rng_) == 1) {
            temperature = 85.0 + temp_dist(rng_) / 10.0;
        }
        if (spike_chance(rng_) == 1) {
            battery = battery_dist(rng_) / 10.0; // low battery
        }

        return TelemetryReading{device_id_, temperature, cpu, battery};
    }

private:
    std::string device_id_;
    std::mt19937 rng_;
};

int main(int argc, char** argv) {
    std::string base_url = "http://localhost:8000";
    std::string device_id = "sim-device-1";
    int interval_seconds = 5;
    int num_readings = 20; // 0 = run forever

    // Minimal manual arg parsing -- fine for a small simulator, would
    // reach for a proper CLI parsing lib if this grew more flags.
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--url" && i + 1 < argc) {
            base_url = argv[++i];
        } else if (arg == "--device-id" && i + 1 < argc) {
            device_id = argv[++i];
        } else if (arg == "--interval" && i + 1 < argc) {
            interval_seconds = std::atoi(argv[++i]);
        } else if (arg == "--count" && i + 1 < argc) {
            num_readings = std::atoi(argv[++i]);
        }
    }

    std::cout << "Simulated device '" << device_id << "' sending to " << base_url << std::endl;

    TelemetryClient client(base_url, /*max_retries=*/3, /*backoff_ms=*/500);
    ReadingSimulator simulator(device_id);

    int sent = 0;
    while (num_readings == 0 || sent < num_readings) {
        TelemetryReading reading = simulator.next();
        SendResult result = client.send(reading);

        if (result.success) {
            std::cout << "[ok] temp=" << reading.temperature_c
                      << " cpu=" << reading.cpu_percent
                      << " battery=" << reading.battery_percent << std::endl;
        } else {
            std::cerr << "[failed after retries] " << result.error_message << std::endl;
        }

        sent++;
        std::this_thread::sleep_for(std::chrono::seconds(interval_seconds));
    }

    return 0;
}
