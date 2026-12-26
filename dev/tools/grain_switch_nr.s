# Replaces tools/grain_switch.s (ART mode locks NOISE FILTER to STANDARD). Same place, same rules for skipping.
# NOISE REDUCT. (setting 0x8441): OFF 0 = grain, ON 1 / AUTO 16 = none.
# The stock getter 0x6F1C0C89 is a plain RAM read; it keeps d2, d3, a2, a3.
	.am33
	.text
	mov	256,d0
	movhu	d0,(30,sp)
	mov	0x8441,d0
	mov	0,a0
	clr	d1
	.byte	0xdd,0,0,0,0,0xc0,0x0c	# call 0x6F1C0C89,[d2,d3],12
	mov	d2,a0
	cmp	0,d0
	beq	2f
	mov	(76,a2),a1
	movhu	(28980,a1),d1
	clr	d0
	cmp	74,d1
	beq	3f
	cmp	83,d1
	beq	3f
	clr	d2
	.byte	0xcc,0,0	# jmp 0x6F5A8499
2:	mov	256,d0
3:	movhu	d0,(32,sp)
	.byte	0xcc,0,0	# jmp 0x6F5A844E
