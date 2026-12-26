# Runs in the job builder in place of 0x6F1FF49F-0x6F1FF4A4 (mov <Grainy curve>,d0), only when a copy asks for the "Grainy curve".
# Colour looks: curve that removes the light added by the grain. Codes 74/83: the TRI-X curve, with that light
# removed first when NOISE REDUCT. is OFF (grain on).
# In: a1 = job options, (a1) = shot data. Out: d0 = curve. a0, a1, d1 are not used again by the stock code; the getter keeps d2, d3, a2, a3.
	.am33
	.text
	mov	(a1),a1
	movhu	(28980,a1),d0
	cmp	74,d0
	beq	1f
	cmp	83,d0
	beq	1f
	mov	0x6F345400,d0
	.byte	0xdc,0,0,0,0	# jmp 0x6F1FF4AD
1:	mov	0x8441,d0
	mov	0,a0
	clr	d1
	.byte	0xdd,0,0,0,0,0xc0,0x0c	# call 0x6F1C0C89,[d2,d3],12
	cmp	0,d0
	beq	2f
	mov	0x6F3170E4,d0
	.byte	0xdc,0,0,0,0	# jmp 0x6F1FF4AD
2:	mov	0x6F345600,d0
	.byte	0xdc,0,0,0,0	# jmp 0x6F1FF4AD
