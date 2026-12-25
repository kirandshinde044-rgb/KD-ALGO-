package com.kdalgo.app

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.view.View

class KDLogoView(context: Context) : View(context) {
    private val gold = Color.rgb(245, 184, 46)
    private val white = Color.rgb(238, 243, 250)
    private val green = Color.rgb(19, 214, 107)
    private val navy = Color.rgb(7, 17, 31)
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val s = minOf(width, height).toFloat()
        val cx = width / 2f
        val cy = height / 2f
        val radius = s * 0.46f
        p.style = Paint.Style.FILL
        p.color = navy
        canvas.drawCircle(cx, cy, radius, p)
        p.style = Paint.Style.STROKE
        p.strokeWidth = s * 0.025f
        p.color = gold
        canvas.drawCircle(cx, cy, radius * 0.96f, p)

        // Rising market candles
        p.style = Paint.Style.FILL
        val candleX = floatArrayOf(.24f,.34f,.44f,.58f,.68f,.78f)
        val candleY = floatArrayOf(.55f,.48f,.52f,.39f,.32f,.23f)
        for (i in candleX.indices) {
            val x = cx - radius + radius * 2f * candleX[i]
            val y = cy - radius + radius * 2f * candleY[i]
            p.color = if (i < 3) Color.rgb(235,65,75) else green
            canvas.drawRect(x, y, x + s*.045f, y + s*.16f, p)
            p.strokeWidth = s*.012f
            canvas.drawLine(x+s*.022f, y-s*.045f, x+s*.022f, y+s*.20f, p)
        }
        // Bull-inspired horns and head mark
        p.color = gold
        p.style = Paint.Style.STROKE
        p.strokeWidth = s*.035f
        p.strokeCap = Paint.Cap.ROUND
        val horns = Path().apply {
            moveTo(cx-s*.19f, cy-s*.18f); quadTo(cx-s*.32f, cy-s*.32f, cx-s*.38f, cy-s*.22f)
            moveTo(cx+s*.19f, cy-s*.18f); quadTo(cx+s*.32f, cy-s*.32f, cx+s*.38f, cy-s*.22f)
        }
        canvas.drawPath(horns,p)
        p.style = Paint.Style.FILL
        canvas.drawCircle(cx, cy-s*.13f, s*.10f, p)
        // KD lettering
        p.color = white
        p.textAlign = Paint.Align.CENTER
        p.typeface = android.graphics.Typeface.create("sans-serif-black", android.graphics.Typeface.BOLD)
        p.textSize = s*.25f
        canvas.drawText("KD", cx, cy+s*.12f, p)
        p.color = gold
        p.textSize = s*.14f
        canvas.drawText("ALGO", cx, cy+s*.29f, p)
        // upward arrow accent
        p.color = green
        p.strokeWidth = s*.025f
        p.style = Paint.Style.STROKE
        val arrow = Path().apply {
            moveTo(cx+s*.18f, cy+s*.02f); lineTo(cx+s*.34f, cy-s*.14f)
            lineTo(cx+s*.34f, cy-s*.07f); moveTo(cx+s*.34f, cy-s*.14f)
            lineTo(cx+s*.27f, cy-s*.14f)
        }
        canvas.drawPath(arrow,p)
    }
}