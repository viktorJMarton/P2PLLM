/*
 * The minimal static API-26 binary uses an 8-byte TLS segment by default.
 * ARM64 Bionic's static loader requires at least 64-byte PT_TLS alignment.
 * This registered dummy TLS object keeps that segment aligned in the QEMU
 * user-mode build only; it has no role in the dynamically linked handset probe.
 */
.section .tdata.p2p_alignment,"awT",%progbits
.p2align 6
.global p2p_tls_align
.type p2p_tls_align,%tls_object
p2p_tls_align:
.byte 1
.size p2p_tls_align, . - p2p_tls_align
