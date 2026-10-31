; carttest.asm
; Atari 2600 / NTSC / test ROM for the 4K-256K bank-switching cart.
; One source, seven builds, picked with a DASM -D symbol; the GAL program is
; pld/<scheme>.jed (pld/make_jed.py):
;   -DFOURK=1   4K   1 x 4K, no hotspots, signature "4K4K"
;   -DF8=1      F8   2 x 4K (8K), hotspots $FFF8-$FFF9
;   -DF6=1      F6   4 x 4K (16K), $FFF6-$FFF9
;   -DF4=1      F4   8 x 4K (32K), $FFF4-$FFFB
;   -DEF=1      EF  16 x 4K (64K), $FFE0-$FFEF, "EFEF"
;   -DDF=1      DF  32 x 4K (128K), $FFC0-$FFDF, "DFDF"
;   -DBF=1      BF  64 x 4K (256K), $FF80-$FFBF, "BFBF"
; The F8/F6/F4 hotspots overlap the signature bytes at $FFF8-$FFFB; those are
; only ever read as hotspots, and Stella doesn't look for them there (run
; those with -bs).
;
; Every bank holds the SAME code (assembled NBANKS times with BANKNUM baked in),
; so execution carries on at the same address after any bank switch.
;
; Every frame:
;   VBLANK    check the bank ID bytes at $F100/$F101 against the bank the
;             program asked for, and read $F000-$F07F, a fixed pattern in the
;             flash: the GAL must turn the flash on there too
;   overscan  read $F080-$F0FF, a second fixed pattern;
;             every FRAMES_PER_BANK frames switch to the next bank by reading
;             HOTSPOT+n
;
; Screen:
;   two big digits = the bank the CPU is actually running in (a ROM constant)
;   passing: dark blue background, steady white digits, counting 00..63
;            (EF: 00..15) again and again (one bank every half second)
;            4K: one bank, so the digits count the half seconds instead,
;            00..99 (they jump back at 55: the count is one byte)
;   failing: ORANGE background, frozen, the digits = the bank the program
;            asked for when the first failure was seen, BLINKING:
;              slow (about once a second)   = wrong bank mapped in
;              fast (about 4 times a second) = $F000-$F0FF did not read back
;                as the flash: the GAL program holds the flash off there
;            (the blink speed is the cue that does not depend on colour)
;   hold FIRE to stay on the current bank; GAME RESET clears a failure and
;   starts again from bank 0
;
; HOTSPOT..HOTSPOT+NBANKS-1 are never code.  The signature at $FFF8 lets Stella detect it.
;
; Build (from this folder):
;   dasm carttest.asm -f3 -DF8=1 -of8test.bin
;   (the others the same way: -DFOURK=1 -o4ktest.bin, -DBF=1 -obftest.bin ...;
;   add -DFAST=1 for one bank per frame, which the simulator uses)
; Run:   Stella bftest.bin   (the signature picks the scheme for BF, DF and EF;
;        -bs <scheme> forces it)

        processor 6502

; --------------------------------------------------------------------
; TIA / RIOT registers used
; --------------------------------------------------------------------

VSYNC   = $00
VBLANK  = $01
WSYNC   = $02
NUSIZ0  = $04
NUSIZ1  = $05
COLUP0  = $06
COLUP1  = $07
COLUBK  = $09
RESP0   = $10
GRP0    = $1B
GRP1    = $1C
HMP0    = $20
HMOVE   = $2A
INPT4   = $0C           ; bit 7 = 0 while the left fire button is held

SWCHB   = $0282         ; bit 0 = 0 while GAME RESET is pressed
INTIM   = $0284
TIM64T  = $0296

ROMWIN  = $F000         ; flash bytes (offset EOR ROMWIN_EOR) read back
BANKID  = $F100         ; BANKNUM, then BANKNUM EOR $FF, in every bank

; --------------------------------------------------------------------
; RIOT RAM (the simulator reads these)
; --------------------------------------------------------------------

Frame    = $80          ; frames spent in this bank
Bank     = $81          ; the bank the program asked for
Pass     = $82          ; completed sweeps of all NBANKS banks
Spare    = $84          ; unused: cleared with the rest on GAME RESET
FailKind = $85          ; 0 = all good; bit 0 = wrong bank, bit 1 = flash window mismatch
FailBank = $86          ; bank where the first failure was seen
OkLo     = $87          ; successful frame checks (16 bits)
OkHi     = $88
Tens8    = $89
Ones8    = $8A
Row      = $8B
Blink    = $8C          ; frame counter for the failure blink

; --------------------------------------------------------------------
; Constants
; --------------------------------------------------------------------

        IFCONST FAST
FRAMES_PER_BANK = 1
        ELSE
FRAMES_PER_BANK = 30    ; half a second per bank: 32 s a sweep (EF: 8 s)
        ENDIF
        IFCONST F8
NBANKS          SET 2
HOTSPOT         SET $FFF8
SCHEME_SET      SET 1
        ENDIF
        IFCONST F6
NBANKS          SET 4
HOTSPOT         SET $FFF6
SCHEME_SET      SET 1
        ENDIF
        IFCONST F4
NBANKS          SET 8
HOTSPOT         SET $FFF4
SCHEME_SET      SET 1
        ENDIF
        IFCONST EF
NBANKS          SET 16
HOTSPOT         SET $FFE0
SCHEME_SET      SET 1
        ENDIF
        IFCONST DF
NBANKS          SET 32
HOTSPOT         SET $FFC0
SCHEME_SET      SET 1
        ENDIF
        IFCONST BF
NBANKS          SET 64
HOTSPOT         SET $FF80
SCHEME_SET      SET 1
        ENDIF
        IFCONST FOURK
NBANKS          SET 1
HOTSPOT         SET $FFF8   ; no hotspots: only the end of the code (never read)
SCHEME_SET      SET 1
        ENDIF
        IFNCONST SCHEME_SET
        ECHO "choose a scheme: -DFOURK=1, -DF8=1, -DF6=1, -DF4=1, -DEF=1, -DDF=1 or -DBF=1"
        ERR
        ENDIF
ROMWIN_EOR      = $A5   ; the byte at ROMWIN+n is n EOR this
ROMWIN_EOR2     = $5A   ; the byte at ROMWIN+128+n is n EOR this (every bit
                        ; differs from ROMWIN+n)
DIGIT_COLOR     = $0E   ; white
PASS_BK         = $82   ; dark blue
FAIL_BK         = $3A   ; orange
ROW_LINES       = 14
TOP_LINES       = 40
BOTTOM_LINES    = 40
P0_X            = 64
P1_X            = 84

; ====================================================================
; One 4K bank, repeated NBANKS times.
; ====================================================================

BANKNUM SET 0

        REPEAT NBANKS

        SUBROUTINE
        org  BANKNUM * $1000
        rorg $F000

WINBYTE SET 0                   ; two fixed patterns: the flash must answer here
        REPEAT 128
        .byte WINBYTE ^ ROMWIN_EOR
WINBYTE SET WINBYTE + 1
        REPEND
WINBYTE SET 0
        REPEAT 128
        .byte WINBYTE ^ ROMWIN_EOR2
WINBYTE SET WINBYTE + 1
        REPEND

        .byte BANKNUM, BANKNUM ^ $FF    ; BANKID

.Start
        sei
        cld
        ldx #0
        txa
        tay
.clear                          ; clear TIA + RIOT RAM, leaves SP = $FF (thanks Andrew Davie)
        dex
        txs
        pha
        bne .clear

        IF NBANKS > 1
        lda HOTSPOT             ; bank 0 (execution continues in bank 0's copy)
        ENDIF
        lda #5
        sta NUSIZ0
        sta NUSIZ1

; --------------------------------------------------------------------
; Frame: 3 VSYNC + 37 VBLANK + 192 visible + 30 overscan = 262 lines
; ...but you knew this already, didn't you?
; --------------------------------------------------------------------

.Frame
        lda #2
        sta VSYNC
        sta WSYNC
        sta WSYNC
        sta WSYNC
        lda #0
        sta VSYNC
        lda #44
        sta TIM64T              ; VBLANK: 43*64+1 = 2753 cycles

        ; --- is this the bank we asked for? ---
        lda BANKID
        cmp Bank
        bne .wrongbank
        lda BANKID+1
        eor #$FF
        cmp Bank
        beq .bankok
.wrongbank
        lda #1
        jsr .Fail
.bankok
        ; --- does the flash still answer in $F000-$F07F? ---
        ; (the upper half is checked in overscan: VBLANK has no time for both)
        ldx #127
.wincheck1
        txa
        eor #ROMWIN_EOR
        cmp ROMWIN,x
        bne .winfail1
        dex
        bpl .wincheck1
        lda FailKind
        bne .windone1
        inc OkLo                ; one more frame checked and passed
        bne .windone1
        inc OkHi
        jmp .windone1
.winfail1
        lda #2
        jsr .Fail
.windone1

        ; --- digits and colours ---
        inc Blink
        ldx #DIGIT_COLOR
        ldy #PASS_BK
        lda FailKind
        bne .failshow
        IF NBANKS > 1
        lda #[BANKNUM / 10] * 8 ; passing: the bank actually mapped in
        sta Tens8
        lda #[BANKNUM - [BANKNUM / 10] * 10] * 8
        sta Ones8
        ELSE
        lda Pass                ; 4K: one bank, so show the half seconds counted, mod 100
.pmod
        cmp #100
        bcc .pdiv
        sbc #100                ; C is set here, and stays set
        bcs .pmod
.pdiv
        ldy #0
.pdiv10
        cmp #10
        bcc .pdone
        sbc #10                 ; C is set here
        iny
        bne .pdiv10
.pdone
        asl
        asl
        asl
        sta Ones8
        tya
        asl
        asl
        asl
        sta Tens8
        ldy #PASS_BK            ; Y held the tens
        ENDIF
        jmp .colours
.failshow                       ; failing: the bank the program asked for
        lda FailBank
        ldy #0
.div10
        cmp #10
        bcc .div10done
        sbc #10                 ; C is set here
        iny
        bne .div10
.div10done
        asl
        asl
        asl
        sta Ones8
        tya
        asl
        asl
        asl
        sta Tens8
        ldy #FAIL_BK
        lda FailKind
        lsr                     ; C = wrong bank
        lda Blink
        bcc .winblink
        and #32                 ; wrong bank: slow blink (about once a second)
        jmp .blinkset
.winblink
        and #8                  ; flash window wrong: fast blink (about four times a second)
.blinkset
        beq .colours
        ldx #FAIL_BK            ; digits vanish into the background: the blink
.colours
        stx COLUP0
        stx COLUP1
        sty COLUBK

        lda #P0_X
        ldx #0
        jsr .PosObject
        lda #P1_X
        ldx #1
        jsr .PosObject
        sta WSYNC
        sta HMOVE

.vblank
        lda INTIM
        bne .vblank
        sta WSYNC
        lda #0
        sta VBLANK

        ldx #TOP_LINES
.top
        sta WSYNC
        dex
        bne .top

        lda #0
        sta Row
.row
        lda Row
        clc
        adc Tens8
        tay
        lda .Font,y
        tax
        lda Row
        clc
        adc Ones8
        tay
        lda .Font,y
        sta WSYNC
        stx GRP0
        sta GRP1
        ldy #ROW_LINES-1
.rowlines
        sta WSYNC
        dey
        bne .rowlines
        inc Row
        lda Row
        cmp #8
        bne .row

        lda #0
        sta GRP0
        sta GRP1
        ldx #BOTTOM_LINES
.bottom
        sta WSYNC
        dex
        bne .bottom

; --------------------------------------------------------------------
; Overscan: check the flash's upper window, then maybe switch banks
; --------------------------------------------------------------------

        lda #2
        sta VBLANK
        lda #36
        sta TIM64T              ; overscan: 35*64+1 = 2241 cycles

        lda SWCHB
        lsr
        bcs .noreset
        ldx #0                  ; GAME RESET: clear everything, back to bank 0
        stx Frame
        stx Bank
        stx Pass
        stx Spare
        stx FailKind
        stx OkLo
        stx OkHi
        IF NBANKS > 1
        lda HOTSPOT
        ENDIF
        jmp .overscan
.noreset
        lda FailKind
        bne .overscan           ; frozen on the failing bank

        ; --- does the flash answer in $F080-$F0FF too? ---
        ldx #127
.wincheck2
        txa
        eor #ROMWIN_EOR2
        cmp ROMWIN+128,x
        bne .winfail2
        dex
        bpl .wincheck2
        jmp .windone2
.winfail2
        lda #2
        jsr .Fail
        jmp .overscan           ; frozen from now on
.windone2

        inc Frame
        lda Frame
        cmp #FRAMES_PER_BANK
        bcc .overscan
        lda #0
        sta Frame
        bit INPT4
        bpl .overscan           ; FIRE held: stay here
        ldx Bank
        inx
        cpx #NBANKS
        bcc .sameSweep
        ldx #0
        inc Pass
.sameSweep
        stx Bank
        IF NBANKS > 1
        lda HOTSPOT,x           ; switch: the next fetch comes from bank X
        ENDIF

.overscan
        lda INTIM
        bne .overscan
        sta WSYNC
        jmp .Frame

; record the first failure (A = kind bit)
.Fail
        ldx FailKind
        bne .already
        ldx Bank
        stx FailBank
.already
        ora FailKind
        sta FailKind
        rts

; position object X (0 = P0, 1 = P1) at pixel A; one line
.PosObject
        sta WSYNC
        sec
.div
        sbc #15
        bcs .div
        eor #7
        asl
        asl
        asl
        asl
        sta HMP0,x
        sta RESP0,x
        rts

.Font
        .byte %00111100,%01100110,%01100110,%01100110,%01100110,%01100110,%00111100,%00000000 ; 0
        .byte %00011000,%00111000,%00011000,%00011000,%00011000,%00011000,%00111100,%00000000 ; 1
        .byte %00111100,%01100110,%00000110,%00001100,%00011000,%00110000,%01111110,%00000000 ; 2
        .byte %00111100,%01100110,%00000110,%00011100,%00000110,%01100110,%00111100,%00000000 ; 3
        .byte %00001100,%00011100,%00111100,%01101100,%01111110,%00001100,%00001100,%00000000 ; 4
        .byte %01111110,%01100000,%01111100,%00000110,%00000110,%01100110,%00111100,%00000000 ; 5
        .byte %00111100,%01100110,%01100000,%01111100,%01100110,%01100110,%00111100,%00000000 ; 6
        .byte %01111110,%00000110,%00001100,%00011000,%00110000,%00110000,%00110000,%00000000 ; 7
        .byte %00111100,%01100110,%01100110,%00111100,%01100110,%01100110,%00111100,%00000000 ; 8
        .byte %00111100,%01100110,%01100110,%00111110,%00000110,%01100110,%00111100,%00000000 ; 9

        IF * > HOTSPOT
        ECHO "bank", BANKNUM, "code runs into the hotspots at", *
        ERR
        ENDIF

; --------------------------------------------------------------------
; the hotspots (padding), the signature Stella detects, vectors
; --------------------------------------------------------------------

        org  BANKNUM * $1000 + $FF8
        rorg $FFF8
        IFCONST F8
        .byte "F8F8"
        ENDIF
        IFCONST F6
        .byte "F6F6"
        ENDIF
        IFCONST F4
        .byte "F4F4"
        ENDIF
        IFCONST EF
        .byte "EFEF"
        ENDIF
        IFCONST DF
        .byte "DFDF"
        ENDIF
        IFCONST BF
        .byte "BFBF"
        ENDIF
        IFCONST FOURK
        .byte "4K4K"
        ENDIF
        .word .Start            ; RESET
        .word .Start            ; IRQ/BRK

BANKNUM SET BANKNUM + 1
        REPEND
