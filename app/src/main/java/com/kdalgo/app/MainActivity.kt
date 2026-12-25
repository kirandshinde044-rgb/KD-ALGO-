package com.kdalgo.app

import android.app.Activity
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONObject

class MainActivity : Activity() {
    private val bg = Color.rgb(12, 18, 32)
    private val card = Color.rgb(24, 34, 54)
    private val accent = Color.rgb(70, 170, 255)
    private val muted = Color.rgb(165, 178, 198)
    private val indexValues = mutableMapOf<String, TextView>()
    private val xmValues = mutableMapOf<String, TextView>()
    private val refreshHandler = Handler(Looper.getMainLooper())
    private var refreshTask: Runnable? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg

        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(22), dp(18), dp(24))
            setBackgroundColor(bg)
        }

        page.addView(label("KD ALGO", 28, Color.WHITE, true))
        page.addView(label("MARKET INTELLIGENCE DASHBOARD", 11, muted, true).apply {
            setPadding(0, dp(3), 0, dp(12))
        })
        val backendStatus = pill("CHECKING BACKEND...", Color.rgb(255, 180, 65))
        page.addView(backendStatus)
        val trendValue = label("WAITING FOR MARKET DATA", 17, Color.WHITE, true)
        val trendNote = label("EMA 9/21 • RSI 14 • ADX 14 • completed 5-minute candles", 11, muted, false)
        checkBackend(backendStatus, trendValue, trendNote)
        refreshTask = object : Runnable {
            override fun run() {
                checkBackend(backendStatus, trendValue, trendNote)
                refreshHandler.postDelayed(this, 15000)
            }
        }
        refreshHandler.postDelayed(refreshTask!!, 15000)

        page.addView(sectionTitle("MARKET INDICES"))
        listOf("NIFTY 50", "BANK NIFTY", "SENSEX").forEach { page.addView(indexCard(it)) }

        page.addView(sectionTitle("KD TREND"))
        page.addView(metricCard("SIGNAL", trendValue, trendNote))

        page.addView(sectionTitle("XM GOLD • READ-ONLY DATA & SUGGESTION"))
        page.addView(xmCard("XAUUSD"))
        page.addView(xmCard("XAUEUR"))
        page.addView(label("XM MT5 sender must be running on your laptop. Suggestions use completed M5 candles only; stale or insufficient data shows WAIT.", 10, muted, false).apply {
            setPadding(dp(2), dp(2), dp(2), dp(4))
        })

        page.addView(sectionTitle("CHART PREVIEW"))
        page.addView(infoCard("ILLUSTRATIVE DEMO CHART", "Sample movement only", "This graph is not a NIFTY, BANK NIFTY or SENSEX price chart."))
        page.addView(DemoChart(this).apply {
            layoutParams = LinearLayout.LayoutParams(-1, dp(170)).apply {
                bottomMargin = dp(10)
            }
            setBackgroundColor(card)
        })

        page.addView(sectionTitle("PAPER TRADING"))
        page.addView(PaperTradingView(this).apply {
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        })

        page.addView(sectionTitle("OPTION CHAIN"))
        page.addView(OptionChainView(this).apply {
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        })

        page.addView(sectionTitle("DATA & SETTINGS"))
        page.addView(label("Enter your Dhan Client ID and Access Token below to verify your Data API connection.", 11, muted, false).apply { setPadding(dp(2), 0, dp(2), dp(8)) })
        page.addView(DhanSettingsView(this).apply {
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        })
        page.addView(infoCard("DATA PROVIDER", "Not connected", "A supported, licensed market-data API is required."))
        page.addView(infoCard("REFRESH TARGET", "Every 1 minute", "Will apply when a provider is connected and its limits allow it."))
        page.addView(infoCard("INDICATOR SETTINGS", "EMA 9 / EMA 21", "RSI 14 • ADX 14 • completed 5-minute candles"))

        page.addView(label(
            "Educational market dashboard only. Demo placeholders are not live prices, verified signals or trade recommendations.",
            11, muted, false
        ).apply { setPadding(dp(2), dp(18), dp(2), 0) })

        setContentView(ScrollView(this).apply {
            isFillViewport = true
            addView(page)
        })
    }

    override fun onDestroy() {
        refreshTask?.let { refreshHandler.removeCallbacks(it) }
        super.onDestroy()
    }

    private fun checkBackend(statusView: TextView, trendValue: TextView, trendNote: TextView) {
        Thread {
            var message = "BACKEND OFFLINE • CHECK CONNECTION"
            var color = Color.rgb(255, 100, 100)
            var signal = "TREND DATA UNAVAILABLE"
            var details = "Check internet connection and backend status."
            try {
                val status = getJsonWithRetry("https://kd-algo-api-uya5.onrender.com/v1/status")
                val mode = status.optString("mode", "DEMO")
                message = "BACKEND CONNECTED • $mode MODE"
                color = Color.rgb(80, 220, 150)

                if (mode == "LIVE_CONFIGURED") {
                    try {
                        val market = getJson("https://kd-algo-api-uya5.onrender.com/v1/market/indices")
                        val rows = market.optJSONArray("indices") ?: throw IllegalStateException("No live index quotes returned.")
                        val liveQuotes = mutableMapOf<String, String>()
                        for (i in 0 until rows.length()) {
                            val row = rows.getJSONObject(i)
                            liveQuotes[row.optString("symbol")] = row.optString("last_price")
                        }
                        runOnUiThread {
                            listOf("NIFTY 50", "BANK NIFTY", "SENSEX").forEach { name ->
                                indexValues[name]?.text = liveQuotes[name]?.let { "₹$it  •  LIVE DHAN" } ?: "QUOTE UNAVAILABLE"
                            }
                        }
                        val trend = getJson("https://kd-algo-api-uya5.onrender.com/v1/analysis/trend?underlying=NIFTY")
                        val analysis = trend.optJSONObject("analysis") ?: JSONObject()
                        signal = analysis.optString("signal", "NO SIGNAL")
                        details = "EMA9 ${analysis.optString("ema9", "--")} • EMA21 ${analysis.optString("ema21", "--")} • RSI ${analysis.optString("rsi14", "--")} • ADX ${analysis.optString("adx14", "--")} • ${analysis.optInt("candles_used", 0)} candles"
                    } catch (error: Exception) {
                        signal = "LIVE TREND UNAVAILABLE"
                        details = error.message ?: "Historical data request failed."
                    }
                } else {
                    runOnUiThread { indexValues.values.forEach { it.text = "--  •  DEMO DATA" } }
                    signal = "DEMO • WAITING FOR DATA API"
                    details = "No live index prices or signals until Dhan Data API is configured and verified."
                }

                try {
                    val xm = getJson("https://kd-algo-api-uya5.onrender.com/v1/xm/market")
                    val rows = xm.optJSONArray("markets") ?: org.json.JSONArray()
                    for (i in 0 until rows.length()) {
                        val row = rows.getJSONObject(i)
                        val symbol = row.optString("symbol")
                        val statusText = row.optString("status", "WAITING_FOR_MT5")
                        val suggestion = row.optString("suggestion", "WAIT")
                        val price = if (row.has("price") && !row.isNull("price")) row.optString("price") else "--"
                        val analysis = row.optJSONObject("analysis") ?: JSONObject()
                        val rsi = analysis.optString("rsi14", "--")
                        val adx = analysis.optString("adx14", "--")
                        val ema9 = analysis.optString("ema9", "--")
                        val ema21 = analysis.optString("ema21", "--")
                        val age = row.optInt("age_seconds", -1)
                        val support = row.optString("support", "--")
                        val resistance = row.optString("resistance", "--")
                        val display = if (statusText == "LIVE") {
                            "$suggestion  •  $statusText\nPrice: $price  |  RSI: $rsi  |  ADX: $adx\nEMA 9: $ema9  |  EMA 21: $ema21\nSupport: $support  |  Resistance: $resistance\nUpdated ${age}s ago • XM MT5 M5"
                        } else {
                            "WAIT  •  $statusText\nPrice: $price  |  Need fresh XM MT5 feed and at least 30 completed M5 candles."
                        }
                        runOnUiThread { xmValues[symbol]?.text = display }
                    }
                } catch (xmError: Exception) {
                    runOnUiThread { xmValues.values.forEach { it.text = "WAIT • XM DATA UNAVAILABLE\n${xmError.message ?: "Check backend connection"}" } }
                }
            } catch (error: Exception) {
                message = "BACKEND UNAVAILABLE • TRY AGAIN"
                signal = "TREND DATA UNAVAILABLE"
                details = error.message ?: "Check internet connection."
            }
            runOnUiThread {
                statusView.text = message
                statusView.setTextColor(color)
                trendValue.text = signal
                trendNote.text = details
            }
        }.start()
    }

    private fun getJsonWithRetry(address: String): JSONObject {
        var lastError: Exception? = null
        repeat(2) { attempt ->
            try {
                return getJson(address)
            } catch (error: Exception) {
                lastError = error
                if (attempt == 0) Thread.sleep(5000)
            }
        }
        throw lastError ?: IllegalStateException("Backend connection failed")
    }

    private fun getJson(address: String): JSONObject {
        val connection = (URL(address).openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            CredentialStore.load(this@MainActivity)?.let { (clientId, accessToken) ->
                setRequestProperty("X-Dhan-Client-Id", clientId)
                setRequestProperty("X-Dhan-Access-Token", accessToken)
            }
            connectTimeout = 30000
            readTimeout = 60000
        }
        try {
            val code = connection.responseCode
            if (code != HttpURLConnection.HTTP_OK) {
                throw IllegalStateException("API HTTP $code")
            }
            return JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
        } finally {
            connection.disconnect()
        }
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
        val quote = label("--  •  DEMO DATA", 13, muted, false).apply {
            setPadding(0, dp(5), 0, 0)
        }
        indexValues[name] = quote
        box.addView(quote)
        return box.also {
            it.layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        }
    }

    private fun xmCard(symbol: String): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(14))
            setBackgroundColor(card)
        }
        box.addView(label(symbol, 16, Color.WHITE, true))
        val value = label("WAIT • WAITING FOR XM MT5 DATA", 12, muted, false).apply {
            setPadding(0, dp(7), 0, 0)
        }
        xmValues[symbol] = value
        box.addView(value)
        return box.also {
            it.layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        }
    }

    private fun metricCard(title: String, value: TextView, note: TextView): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(14), dp(16), dp(14))
            setBackgroundColor(card)
        }
        box.addView(label(title, 11, muted, true))
        value.setPadding(0, dp(6), 0, dp(4))
        box.addView(value)
        box.addView(note)
        return box.also {
            it.layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        }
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
        return box.also {
            it.layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(9) }
        }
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

    private class DemoChart(context: android.content.Context) : View(context) {
        private val grid = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.rgb(57, 70, 91)
            strokeWidth = 1f
            style = Paint.Style.STROKE
        }
        private val line = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.rgb(70, 170, 255)
            strokeWidth = 3f
            style = Paint.Style.STROKE
            strokeCap = Paint.Cap.ROUND
            strokeJoin = Paint.Join.ROUND
        }
        private val text = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.rgb(165, 178, 198)
            textSize = 11f
        }

        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            val left = 24f
            val right = width - 18f
            val top = 18f
            val bottom = height - 24f
            for (i in 0..3) {
                val y = top + (bottom - top) * i / 3f
                canvas.drawLine(left, y, right, y, grid)
            }
            val points = floatArrayOf(
                0.00f,0.68f, 0.10f,0.58f, 0.20f,0.63f, 0.30f,0.42f,
                0.40f,0.50f, 0.50f,0.36f, 0.60f,0.45f, 0.70f,0.27f,
                0.80f,0.34f, 0.90f,0.18f, 1.00f,0.24f
            )
            val path = Path()
            for (i in points.indices step 2) {
                val x = left + (right - left) * points[i]
                val y = top + (bottom - top) * points[i + 1]
                if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
            }
            canvas.drawPath(path, line)
            canvas.drawText("DEMO ONLY", left, height - 7f, text)
        }
    }
}
