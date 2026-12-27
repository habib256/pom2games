/*
 * P-LAB TMS9918 (Apple-1) — cc65 C runtime, POM1 CodeTank port
 * Hardware: P-LAB TMS9918 graphic card, Claudio Parmigiani (P-LAB).
 * Software: derived from Antonino "Nino" Porcino's apple1-videocard-lib
 *   (https://github.com/nippur72/apple1-videocard-lib).
 * Upstream license: unspecified at time of fork (2026-05). Preserve attribution.
 * Ported to the Apple II + E-Z Color card from POM1 dev/lib/tms9918c @ 662486c.
 */
#ifndef UTILS_H
#define UTILS_H

typedef unsigned char byte;
typedef unsigned int word;
typedef unsigned long dword;

#define POKE(a, b) (*((volatile unsigned char *)(unsigned)(a)) = (unsigned char)(b))
#define PEEK(a)      (*((volatile unsigned char *)(unsigned)(a)))

#define HIBYTE(c) ((unsigned char)(((unsigned)(c)) >> 8))
#define LOBYTE(c) ((unsigned char)(((unsigned)(c)) & 0xFF))

/* POM1 paces back-to-back VDP accesses with this macro. Here every access
 * goes through ez_c.s, which already waits 18 cycles after it. */
#define TMS_IO_DELAY() ((void)0)
/* Where a status read done for its side effect goes (cc65 -O drops a
 * volatile read whose value is unused). */
extern volatile unsigned char tms_io_sink;

#endif