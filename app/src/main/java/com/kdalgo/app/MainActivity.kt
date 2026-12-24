package com.kdalgo.app

import android.app.Activity
import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class MainActivity : Activity() {
    private val bg = Color.rgb(12, 18, 32)
    private val card = Color.rgb(24, 34, 54)
    private val accent = Color.rgb(70, 170, 255)
    private val muted = Color.rgb(165, 178, 198)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg
        window.decorView.systemUiVisibility = 0

        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(22), dp(18), dp(24))
            setBackgroundColor(bg)
        }

        page.addView(label("KD ALGO", 28, Color.WHITE, true))
        page.addView(label("MARKET INTELLIGENCE DASHBOARD", 11, muted, true).also {
            it.setPadding(0, dp(3), 0, dp(12))
        })
        page.addView(pill("DEMO MODE • LIVE DATA NOT CONNECTED", Color.rgb(255, 180, 65)))

        page.addView(sectionTitle("MARKET INDICES"))
        listOf("NIFTY 50", "BANK NIFTY", "SENSEX").forEach {
            page.addView(indexCard(it))
        }

        page.addView(sectionTitle("KD TREND"))
        page.addView(infoCard("SIGNAL", "WAITING FOR MARKET DATA", "EMA 9/21  •  RSI 14  •  ADX 14"))

        page.addView(sectionTitle("ATM OPTION PREMIUM"))
        page.addView(infoCard("CALL (CE)", "--", "PUT (PE): --"))
        page.addView(infoCard("COMBINED ATM COST", "--", "Premium data not connected"))

        page.addView(sectionTitle("DATA STATUS"))
        page.addView(infoCard("PROVIDER", "Not connected", "Connect a supported market-data API in a later setup step."))

        page.addView(label(
            "Educational market dashboard only. Demo placeholders are not live prices or trade recommendations.",
            11, muted, false
        ).apply { setPadding(dp(2), dp(18), dp(2), 0) })

        val scroll = ScrollView(this).apply {
            isFillViewport = true
            addView(page)
        }
        setContentView(scroll)
    }

    private fun sectionTitle(text: String) = label(text, 13, accent, true).apply {
        setPadding(dp(2), dp(22), 0, dp(9))
    }

    private fun indexCard(name: String): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(13), dp(16), dp(13))
            setBackgroundColor(card)
        }
        box.addView(label(name, 15, Color.WHITE, true))
        box.addView(label("--  •  DEMO DATA", 13, muted, false).apply {
            setPadding(0, dp(5), 0, 0)
        })
        val params = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        return box.also { it.layoutParams = params }
    }

    private fun infoCard(title: String, value: String, note: String): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(14))
            setBackgroundColor(card)
        }
        box.addView(label(title, 11, muted, true))
        box.addView(label(value, 17, Color.WHITE, true).apply {
            setPadding(0, dp(6), 0, dp(4))
        })
        box.addView(label(note, 11, muted, false))
        val params = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        return box.also { it.layoutParams = params }
    }

    private fun pill(text: String, color: Int) = label(text, 10, color, true).apply {
        gravity = Gravity.CENTER
        setPadding(dp(12), dp(9), dp(12), dp(9))
        setBackgroundColor(card)
    }

    private fun label(text: String, size: Int, color: Int, bold: Boolean): TextView =
        TextView(this).apply {
            this.text = text
            textSize = size.toFloat()
            setTextColor(color)
            if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
        }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
