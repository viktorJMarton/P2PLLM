// Standalone probe of the two staged MP-SPDZ lab objects, not a party binary.
#include "Networking/ServerSocket.h"
#include "Networking/sockets.h"
#include "Processor/OnlineOptions.h"
#include "Tools/octetStream.h"

#include <cstdlib>
#include <cstring>
#include <iostream>
#include <stdexcept>

OnlineOptions::OnlineOptions() = default;
OnlineOptions OnlineOptions::singleton;
std::string octetStream::str() const { std::abort(); }
void exit_error(const std::string& message) { throw std::runtime_error(message); }
Processor_Error::Processor_Error(const char* message) : msg(message) {}
IO_Error::IO_Error(const std::string& message) : ans(message) {}

static unsigned binds, connects, resolutions;
static bool loopback(const sockaddr* address, socklen_t length)
{
    return length == sizeof(sockaddr_in) && address->sa_family == AF_INET
        && reinterpret_cast<const sockaddr_in*>(address)->sin_addr.s_addr
            == htonl(INADDR_LOOPBACK);
}

extern "C" int __real_bind(int, const sockaddr*, socklen_t);
extern "C" int __wrap_bind(int fd, const sockaddr* addr, socklen_t size)
{
    if (!loopback(addr, size)) std::abort();
    ++binds;
    return __real_bind(fd, addr, size);
}

extern "C" int __real_connect(int, const sockaddr*, socklen_t);
extern "C" int __wrap_connect(int fd, const sockaddr* addr, socklen_t size)
{
    if (!loopback(addr, size)) std::abort();
    ++connects;
    return __real_connect(fd, addr, size);
}

extern "C" int __real_getaddrinfo(const char*, const char*, const addrinfo*, addrinfo**);
extern "C" int __wrap_getaddrinfo(
    const char* host, const char* service, const addrinfo* hints, addrinfo** result)
{
    if (!host || std::strcmp(host, "127.0.0.1") || hints->ai_family != AF_INET
        || hints->ai_flags != AI_NUMERICHOST) std::abort();
    ++resolutions;
    return __real_getaddrinfo(host, service, hints, result);
}

class TestListener : public ServerSocket
{
public:
    TestListener() : ServerSocket(0) {}
    int listener_fd() const { return main_socket; }
};

int main()
{
    // Do not start the MP-SPDZ accept thread; the kernel queues the connection.
    // The test process exits directly rather than invoking its thread destructor.
    auto* listener = new TestListener;
    sockaddr_in local{};
    socklen_t length = sizeof(local);
    if (getsockname(listener->listener_fd(), reinterpret_cast<sockaddr*>(&local), &length)
        || !loopback(reinterpret_cast<sockaddr*>(&local), length) || !local.sin_port)
        return 2;
    int fd = -1;
    set_up_client_socket(fd, "127.0.0.1", ntohs(local.sin_port));
    close(fd);
    for (const char* disallowed : {"localhost", "192.0.2.1", ""}) {
        try {
            set_up_client_socket(fd, disallowed, ntohs(local.sin_port));
            return 3;
        } catch (const std::runtime_error& error) {
            if (std::strcmp(error.what(), "Synthetic lab: IPv4 destination must be 127.0.0.1"))
                return 4;
        }
    }
    if (binds != 1 || connects != 1 || resolutions != 1) return 5;
    close(listener->listener_fd());
    std::cout << "1 loopback bind and connect; 3 destinations rejected before resolution\n"
              << std::flush;
    std::_Exit(0);
}
