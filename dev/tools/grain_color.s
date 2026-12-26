# Runs inside the stock grain step 0x6F5A839D, in place of 0x6F5A848A-0x6F5A8492 (job options of the last copy).
# Stock always stores mono = 1 (64,sp) and "Grainy curve" = 2 (68,sp). Keep that for art codes 74/83 only.
# In: a2 = shot object, a0 = a2, a1 = job. Uses d0 only; a0 is restored.
	.am33
	.text
	mov	(76,a2),a0
	movhu	(28980,a0),d0
	mov	a2,a0
	cmp	74,d0
	beq	1f
	cmp	83,d0
	beq	1f
	clr	d0
	mov	d0,(64,sp)
	bra	2f
1:	mov	1,d0
	mov	d0,(64,sp)
	mov	2,d0
2:	movhu	d0,(68,sp)
	.byte	0xcc		# jmp 0x6F5A8493 (rel16 filled in by tools/films.py)
	.byte	0,0
