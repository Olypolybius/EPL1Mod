# Runs inside the stock grain step, in place of 0x6F5A8445-0x6F5A844D (stores the two blend weights, both 256).
# NOISE FILTER (shot data +28988, s8): OFF -2 = full grain, LOW -1 = half, STANDARD 0 / HIGH 1 = none.
# None: colour looks skip the blend and the last copy (go to the stock "free the work buffer" code with status 0);
# codes 74/83 still need the last copy for their curve, so they blend with grain weight 0.
# In: a2 = shot object, a0 = d2 = blend job. a1, d0, d1 are free here (the next stock instructions reload them).
	.am33
	.text
	mov	256,d0
	movhu	d0,(30,sp)
	mov	(76,a2),a1
	movbu	(28988,a1),d1
	extb	d1
	cmp	-2,d1
	beq	3f
	cmp	-1,d1
	beq	2f
	movhu	(28980,a1),d1
	clr	d0
	cmp	74,d1
	beq	3f
	cmp	83,d1
	beq	3f
	clr	d2
	.byte	0xcc,0,0	# jmp 0x6F5A8499
2:	mov	128,d0
3:	movhu	d0,(32,sp)
	.byte	0xcc,0,0	# jmp 0x6F5A844E
