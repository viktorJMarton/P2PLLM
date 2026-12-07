/* Additive socket restrictions for trusted x86-64 Linux build tools. */
#define _GNU_SOURCE
#include <errno.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <stddef.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#if !defined(__linux__) || !defined(__x86_64__) || defined(__ILP32__)
#error "This laboratory wrapper is native x86-64 Linux only."
#endif

#define VERIFY_ARCH BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch))
#define LOAD_SYSCALL BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr))
#define KILL BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS)
#define DENY(nr) BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (nr), 0, 1), \
                 BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | ENETDOWN)

static int install_filter(void)
{
    static struct sock_filter insn[] = {
        VERIFY_ARCH,
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, AUDIT_ARCH_X86_64, 1, 0), KILL,
        LOAD_SYSCALL,
        BPF_JUMP(BPF_JMP | BPF_JGE | BPF_K, 0x40000000U, 0, 1), KILL,
        DENY(SYS_socket), DENY(SYS_socketpair), DENY(SYS_connect), DENY(SYS_bind),
        DENY(SYS_listen), DENY(SYS_accept), DENY(SYS_accept4),
        DENY(SYS_sendto), DENY(SYS_sendmsg), DENY(SYS_sendmmsg),
        DENY(SYS_recvfrom), DENY(SYS_recvmsg), DENY(SYS_recvmmsg),
        DENY(SYS_io_uring_setup), DENY(SYS_io_uring_enter), DENY(SYS_io_uring_register),
        DENY(SYS_pidfd_getfd),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog program = { .len = sizeof(insn)/sizeof(insn[0]), .filter = insn };
    return prctl(PR_SET_NO_NEW_PRIVS, 1L, 0L, 0L, 0L) ||
           prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program);
}

int main(int argc, char **argv)
{
    if (argc < 2 || argv[1][0] != '/') {
        fputs("usage: socket-deny-build /absolute/tool [argument ...]\n", stderr);
        return 2;
    }
    for (int fd = 0; fd < 3; ++fd) {
        struct stat st;
        if (fstat(fd, &st) || S_ISSOCK(st.st_mode)) {
            fputs("refusing missing or socket-backed standard streams\n", stderr);
            return 2;
        }
    }
    if (syscall(SYS_close_range, 3U, ~0U, 0U) || install_filter()) {
        fputs("refusing to start: socket restriction unavailable\n", stderr);
        return 2;
    }
    char *env[] = {"PATH=/usr/bin:/bin", "LC_ALL=C", "HOME=/nonexistent", NULL};
    execve(argv[1], argv + 1, env);
    fputs("restricted build tool did not start\n", stderr);
    return 2;
}
