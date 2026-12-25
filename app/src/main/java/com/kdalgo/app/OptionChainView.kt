package com.kdalgo.app

import android.content.Context
import android.graphics.Color
import android.text.InputType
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
            layoutParams = LayoutParams(-1, dp(360)).apply { topMargin = dp(10) }
        }
        addView(scroll)
    }

    private data class StrikeRow(
        val strike: Double,
        val ceLtp: Double,
        val ceOi: Double,
        val peLtp: Double,
        val peOi: Double
    )

    private fun number(obj: JSONObject, key: String): Double {
        val value = obj.opt(key)
        return when (value) {
            is Number -> value.toDouble()
            is String -> value.toDoubleOrNull() ?: 0.0
            else -> 0.0
        }.let { if (it.isFinite() && it > 0.0) it else 0.0 }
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
                val direction = request("https://kd-algo-api-uya5.onrender.com/v1/analysis/options-direction?underlying=$symbol&expiry=$expiry")
                val directionAnalysis = direction.optJSONObject("analysis")
                    ?: throw IllegalStateException("Option-chain direction analysis is unavailable.")
                val strikes = chain.optJSONArray("chain") ?: throw IllegalStateException("No strike rows returned.")
                if (strikes.length() == 0) throw IllegalStateException("Option-chain response contains no strike rows.")

                val allRows = (0 until strikes.length()).map { index ->
                    val row = strikes.getJSONObject(index)
                    val ce = row.optJSONObject("ce") ?: JSONObject()
                    val pe = row.optJSONObject("pe") ?: JSONObject()
                    StrikeRow(
                        strike = number(row, "strike"),
                        ceLtp = number(ce, "ltp"),
                        ceOi = number(ce, "oi"),
                        peLtp = number(pe, "ltp"),
                        peOi = number(pe, "oi")
                    )
                }.filter { it.strike > 0.0 }.sortedBy { it.strike }

                if (allRows.isEmpty()) throw IllegalStateException("No valid strike/OI values returned.")
                val totalCeOi = allRows.sumOf { it.ceOi }
                val totalPeOi = allRows.sumOf { it.peOi }
                val pcr = if (totalCeOi > 0.0) totalPeOi / totalCeOi else null
                val strongestCall = allRows.filter { it.ceOi > 0.0 }.maxByOrNull { it.ceOi }
                val strongestPut = allRows.filter { it.peOi > 0.0 }.maxByOrNull { it.peOi }

                // Simplified expiry payoff estimate: choose the listed strike with
                // the lowest aggregate intrinsic payout using the OI snapshot.
                val maxPain = allRows.minByOrNull { settlement ->
                    allRows.sumOf { option ->
                        (kotlin.math.max(settlement.strike - option.strike, 0.0) * option.ceOi) +
                        (kotlin.math.max(option.strike - settlement.strike, 0.0) * option.peOi)
                    }
                }

                val atm = chain.optString("atm_strike", "--")
                val lines = StringBuilder()
                lines.append("Underlying: $symbol\nSpot: ").append(chain.optString("spot", "--"))
                    .append("\nExpiry: ").append(expiry)
                    .append("\nATM strike: ").append(atm)
                    .append("\nATM CE: ").append(chain.optJSONObject("ce")?.optString("ltp", "--") ?: "--")
                    .append("   ATM PE: ").append(chain.optJSONObject("pe")?.optString("ltp", "--") ?: "--")
                    .append("\nCombined ATM premium: ").append(chain.optString("combined_atm_premium", "--"))

                lines.append("\n\n--- OPTION CHAIN ANALYSIS ---\n")
                lines.append("PCR (OI): ").append(pcr?.let { String.format(Locale.US, "%.2f", it) } ?: "N/A")
                lines.append(if (pcr == null) " • CE OI unavailable\n" else when {
                    pcr > 1.2 -> " • Put OI higher\n"
                    pcr < 0.8 -> " • Call OI higher\n"
                    else -> " • OI relatively balanced\n"
                })
                lines.append("Highest Call OI / Resistance area: ")
                    .append(strongestCall?.let { String.format(Locale.US, "%.2f", it.strike) } ?: "N/A").append("\n")
                lines.append("Highest Put OI / Support area: ")
                    .append(strongestPut?.let { String.format(Locale.US, "%.2f", it.strike) } ?: "N/A").append("\n")
                lines.append("Estimated Max Pain: ")
                    .append(maxPain?.let { String.format(Locale.US, "%.2f", it.strike) } ?: "N/A").append("\n")
                lines.append("Total CE OI: ").append(String.format(Locale.US, "%.0f", totalCeOi))
                    .append("   Total PE OI: ").append(String.format(Locale.US, "%.0f", totalPeOi))
                lines.append("\n\n--- KD ALGO DIRECTION ---\n")
                lines.append("Suggestion: ").append(directionAnalysis.optString("suggestion", "WAIT"))
                    .append("  | Confidence: ").append(directionAnalysis.optInt("confidence", 0)).append("%\n")
                lines.append("Bias: ").append(directionAnalysis.optString("bias", "UNKNOWN")).append("\n")
                lines.append("PCR: ").append(directionAnalysis.optString("pcr", "N/A"))
                    .append("  | Near ATM PCR: ").append(directionAnalysis.optString("near_atm_pcr", "N/A")).append("\n")
                lines.append("OI Resistance: ").append(directionAnalysis.optString("call_oi_resistance", "N/A"))
                    .append("  | OI Support: ").append(directionAnalysis.optString("put_oi_support", "N/A")).append("\n")
                val checks = directionAnalysis.optJSONArray("checks")
                if (checks != null) for (i in 0 until checks.length()) {
                    lines.append("• ").append(checks.optString(i)).append("\n")
                }
                lines.append(directionAnalysis.optString("caution", "No trade instruction.")).append("\n")
                lines.append("\nNote: OI-based levels and Max Pain are estimates, not guaranteed support/resistance or trade signals.\n")

                lines.append("\nSTRIKE       CE LTP       CE OI       PE LTP       PE OI\n")
                val atmValue = atm.toDoubleOrNull() ?: (chain.optDouble("spot"))
                val displayRows = allRows.sortedBy { kotlin.math.abs(it.strike - atmValue) }
                    .take(11).sortedBy { it.strike }
                displayRows.forEach { row ->
                    lines.append(String.format(Locale.US, "%-11.2f %-12s %-11s %-12s %s\n",
                        row.strike,
                        if (row.ceLtp > 0.0) String.format(Locale.US, "%.2f", row.ceLtp) else "--",
                        if (row.ceOi > 0.0) String.format(Locale.US, "%.0f", row.ceOi) else "--",
                        if (row.peLtp > 0.0) String.format(Locale.US, "%.2f", row.peLtp) else "--",
                        if (row.peOi > 0.0) String.format(Locale.US, "%.0f", row.peOi) else "--"))
                }
                post {
                    status.text = "LIVE DATA • DHAN • OI ANALYSIS • Read-only"
                    result.text = lines.toString()
                }
            } catch (error: Exception) {
                post {
                    status.text = error.message ?: "Option-chain request failed."
                    result.text = "No verified option-chain data available."
                }
            }
        }.start()
    }

    private fun request(address: String): JSONObject {
        val connection = (URL(address).openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            CredentialStore.load(context)?.let { (clientId, accessToken) ->
                setRequestProperty("X-Dhan-Client-Id", clientId)
                setRequestProperty("X-Dhan-Access-Token", accessToken)
            }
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
