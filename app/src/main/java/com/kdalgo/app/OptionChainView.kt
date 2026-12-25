package com.kdalgo.app

import android.content.Context
import android.graphics.Color
import android.text.InputType
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

/** Read-only option-chain viewer. It never places broker orders. */
class OptionChainView(context: Context) : LinearLayout(context) {
    private val panel = Color.rgb(24, 34, 54)
    private val muted = Color.rgb(165, 178, 198)
    private val expiryInput = EditText(context).apply {
        hint = "Expiry date YYYY-MM-DD"
        setHintTextColor(muted)
        setTextColor(Color.WHITE)
        textSize = 14f
        inputType = InputType.TYPE_CLASS_DATETIME
        setSingleLine(true)
        setPadding(dp(12), dp(8), dp(12), dp(8))
        setBackgroundColor(Color.rgb(38, 51, 73))
    }
    private val symbolInput = EditText(context).apply {
        setText("NIFTY")
        setHint("NIFTY / BANKNIFTY / SENSEX")
        setHintTextColor(muted)
        setTextColor(Color.WHITE)
        textSize = 14f
        setSingleLine(true)
        setPadding(dp(12), dp(8), dp(12), dp(8))
        setBackgroundColor(Color.rgb(38, 51, 73))
    }
    private val status = TextView(context).apply {
        text = "DEMO • Option-chain API is waiting for verified live data."
        setTextColor(muted)
        textSize = 12f
    }
    private val result = TextView(context).apply {
        text = "No live option-chain data loaded."
        setTextColor(Color.WHITE)
        textSize = 12f
    }

    init {
        orientation = VERTICAL
        setPadding(dp(14), dp(14), dp(14), dp(14))
        setBackgroundColor(panel)
        addView(TextView(context).apply {
            text = "READ-ONLY • NO BROKER ORDERS"
            textSize = 11f
            setTextColor(Color.rgb(80, 220, 150))
        })
        addView(symbolInput, LayoutParams(-1, dp(46)).apply { topMargin = dp(10) })
        addView(expiryInput, LayoutParams(-1, dp(46)).apply { topMargin = dp(8) })
        addView(Button(context).apply {
            text = "LOAD OPTION CHAIN"
            setOnClickListener { loadChain() }
        }, LayoutParams(-1, dp(46)).apply { topMargin = dp(8) })
        addView(status, LayoutParams(-1, -2).apply { topMargin = dp(10) })
        val scroll = ScrollView(context).apply {
            addView(result)
            layoutParams = LayoutParams(-1, dp(300)).apply { topMargin = dp(10) }
        }
        addView(scroll)
    }

    private fun loadChain() {
        val symbol = symbolInput.text.toString().trim().uppercase(Locale.US)
        val expiry = expiryInput.text.toString().trim()
        if (symbol !in setOf("NIFTY", "BANKNIFTY", "SENSEX")) {
            status.text = "Enter NIFTY, BANKNIFTY or SENSEX."
            return
        }
        if (!expiry.matches(Regex("\\d{4}-\\d{2}-\\d{2}"))) {
            status.text = "Expiry must use YYYY-MM-DD format."
            return
        }
        status.text = "Connecting to KD ALGO backend..."
        result.text = ""
        Thread {
            try {
                val statusJson = request("https://kd-algo-api-uya5.onrender.com/v1/status")
                if (statusJson.optString("mode") != "LIVE_CONFIGURED") {
                    throw IllegalStateException("DEMO MODE: Dhan Data API credentials, entitlement and verified instrument IDs are not configured.")
                }
                val chain = request("https://kd-algo-api-uya5.onrender.com/v1/options/chain?underlying=$symbol&expiry=$expiry")
                val strikes = chain.optJSONArray("chain") ?: throw IllegalStateException("No strike rows returned.")
                val atm = chain.optString("atm_strike", "--")
                val lines = StringBuilder()
                lines.append("Underlying: $symbol\nSpot: ").append(chain.optString("spot", "--"))
                    .append("\nExpiry: ").append(expiry)
                    .append("\nATM strike: ").append(atm)
                    .append("\nATM CE: ").append(chain.optJSONObject("ce")?.optString("ltp", "--") ?: "--")
                    .append("   ATM PE: ").append(chain.optJSONObject("pe")?.optString("ltp", "--") ?: "--")
                    .append("\nCombined ATM premium: ").append(chain.optString("combined_atm_premium", "--"))
                    .append("\n\nSTRIKE       CE LTP       CE OI       PE LTP       PE OI\n")
                val atmValue = atm.toDoubleOrNull() ?: 0.0
                val rows = (0 until strikes.length()).map { strikes.getJSONObject(it) }
                    .sortedBy { kotlin.math.abs(it.optDouble("strike") - atmValue) }.take(11)
                    .sortedBy { it.optDouble("strike") }
                rows.forEach { row ->
                    val ce = row.optJSONObject("ce") ?: JSONObject()
                    val pe = row.optJSONObject("pe") ?: JSONObject()
                    lines.append(String.format(Locale.US, "%-11.2f %-12s %-11s %-12s %s\n",
                        row.optDouble("strike"), ce.optString("ltp", "--"), ce.optString("oi", "--"),
                        pe.optString("ltp", "--"), pe.optString("oi", "--")))
                }
                runOnUiThread {
                    status.text = "LIVE DATA • DHAN • Read-only"
                    result.text = lines.toString()
                }
            } catch (error: Exception) {
                runOnUiThread {
                    status.text = error.message ?: "Option-chain request failed."
                    result.text = "No verified option-chain data available."
                }
            }
        }.start()
    }

    private fun request(address: String): JSONObject {
        val connection = (URL(address).openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 30000
            readTimeout = 60000
        }
        try {
            val code = connection.responseCode
            if (code != HttpURLConnection.HTTP_OK) throw IllegalStateException("API HTTP $code")
            return JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
        } finally {
            connection.disconnect()
        }
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
