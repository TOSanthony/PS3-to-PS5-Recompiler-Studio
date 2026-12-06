// SPDX-License-Identifier: GPL-3.0-or-later
// Input is the canonical 48 kHz stereo PCM WAV produced by the Studio decoder.
#include "at9.h"

#include <array>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
uint32_t little_endian(const uint8_t* bytes, unsigned size)
{
    uint32_t value = 0;
    for (unsigned index = 0; index < size; ++index)
        value |= uint32_t(bytes[index]) << (8 * index);
    return value;
}

at9::Audio read_pcm(const std::filesystem::path& path)
{
    std::ifstream input(path, std::ios::binary);
    std::array<uint8_t, 44> header{};
    if (!input.read(reinterpret_cast<char*>(header.data()), header.size()) ||
        std::memcmp(header.data(), "RIFF", 4) != 0 ||
        std::memcmp(header.data() + 8, "WAVEfmt ", 8) != 0 ||
        little_endian(header.data() + 16, 4) != 16 ||
        little_endian(header.data() + 20, 2) != 1 ||
        little_endian(header.data() + 22, 2) != 2 ||
        little_endian(header.data() + 24, 4) != 48000 ||
        little_endian(header.data() + 34, 2) != 16 ||
        std::memcmp(header.data() + 36, "data", 4) != 0)
        throw std::runtime_error("Expected 48 kHz stereo 16-bit PCM WAV");

    const uint32_t length = little_endian(header.data() + 40, 4);
    if (!length || length % 4 || length > 48000u * 4 * 120)
        throw std::runtime_error("PCM audio is empty or too long for SND0");
    std::vector<uint8_t> bytes(length);
    if (!input.read(reinterpret_cast<char*>(bytes.data()), bytes.size()))
        throw std::runtime_error("Incomplete PCM audio");

    at9::Audio audio{48000, 2, {}};
    audio.pcm.reserve(bytes.size() / 2);
    for (size_t offset = 0; offset < bytes.size(); offset += 2)
    {
        int sample = little_endian(bytes.data() + offset, 2);
        if (sample >= 32768)
            sample -= 65536;
        audio.pcm.push_back(sample / 32768.0f);
    }
    return audio;
}
}

int main(int argc, char** argv)
{
    try
    {
        if (argc != 3)
            throw std::runtime_error("Usage: atrac9-studio INPUT.wav OUTPUT.at9");
        const auto audio = read_pcm(argv[1]);
        at9::Options options;
        options.bitrate_kbps = 144;
        options.duration_sec = audio.pcm.size() / 96000.0;
        options.normalize = false;
        options.fade_in = options.fade_out = 0;
        const auto result = at9::make_snd0(audio, options);
        if (result.seconds + 1.0 / 48000 < options.duration_sec)
            throw std::runtime_error("Audio exceeds the 2 MiB SND0 limit");
        const auto destination = std::filesystem::path(argv[2]);
        std::ofstream output(destination, std::ios::binary);
        output.write(reinterpret_cast<const char*>(result.at9.data()), result.at9.size());
        output.close();
        if (!output)
            throw std::runtime_error("Failed to write ATRAC9 output");
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
