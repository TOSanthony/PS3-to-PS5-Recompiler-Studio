// Package the bundled Studio core for the development launcher.
#include "self_container.hpp"
#include "hash.hpp"
#include "studio_template.hpp"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>

int main(int argc, char** argv)
{
    if (argc != 3) return 2;
    try {
        std::ifstream input(std::filesystem::path(argv[1]), std::ios::binary | std::ios::ate);
        if (!input || input.tellg() != static_cast<std::streamoff>(core_size))
            throw std::runtime_error("Studio runtime size mismatch");
        ps5::self::Bytes elf(core_size);
        input.seekg(0);
        if (!input.read(reinterpret_cast<char*>(elf.data()), elf.size()) ||
            ps5::crypto::sha256(elf) != core_sha)
            throw std::runtime_error("Studio runtime checksum mismatch");

        constexpr char tag[] = "RPCS3UPD_SLOT_V1";
        constexpr std::size_t tag_size = sizeof(tag) - 1;
        constexpr std::size_t capacity = 2 * 1024 * 1024;
        static_assert(slot_offset + capacity <= core_size);
        if (std::memcmp(elf.data() + slot_offset, tag, tag_size) != 0)
            throw std::runtime_error("Studio manifest slot mismatch");
        auto* length = elf.data() + slot_offset + tag_size;
        auto* payload = length + sizeof(std::uint32_t);
        const auto limit = capacity - tag_size - sizeof(std::uint32_t);
        std::cin.read(reinterpret_cast<char*>(payload), limit);
        const auto count = static_cast<std::uint32_t>(std::cin.gcount());
        if (std::cin.bad() || (count == limit && std::cin.peek() != std::char_traits<char>::eof()))
            throw std::runtime_error("Invalid manifest length");
        std::memcpy(length, &count, sizeof(count));

        ps5::self::SignOptions options;
        options.magic = ps5::self::kAlternateMagic;
        const auto packaged = ps5::self::sign(elf, options);
        std::ofstream output(std::filesystem::path(argv[2]), std::ios::binary);
        output.write(reinterpret_cast<const char*>(packaged.data()), packaged.size());
        output.close();
        if (!output) throw std::runtime_error("Cannot write Studio EBOOT");
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
