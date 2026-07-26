FROM ubuntu:24.04 AS build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake libcurl4-openssl-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
COPY . .
RUN cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build

FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends \
    libcurl4 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=build /src/build/telemetry_device /usr/local/bin/telemetry_device

ENTRYPOINT ["telemetry_device"]
CMD ["--url", "http://backend:8000", "--device-id", "sim-device-1", "--interval", "5", "--count", "0"]
