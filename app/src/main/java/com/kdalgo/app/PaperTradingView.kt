package com.kdalgo.app

import android.content.Context
import android.graphics.Color
import android.text.InputType
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

/** Local-only paper trading simulator. It never sends orders to a broker. */
class PaperTradingView(context: Context) : LinearLayout(context) {
    private val prefs = context.getSharedPreferences("kd_paper_trading", Context.MODE_PRIVATE)
    private val panel = Color.rgb(24, 34, 54)
    private val muted = Color.rgb(165, 178, 198)
    private val green = Color.rgb(80, 220, 150)
    private val red = Color.rgb(255, 110, 110)
    private val priceInput = input("Enter simulated entry price")
    private val qtyInput = input("Quantity (whole units)", true)
    private val exitInput = input("Enter simulated exit price")
    private val balanceText = text("", 18, Color.WHITE, true)
    private val positionText = text("", 13, Color.WHITE, false)
    private val resultText = text("", 13, muted, false)
    private val historyText = text("", 12, muted, false)

    init {
        orientation = VERTICAL
        setPadding(dp(16), dp(16), dp(16), dp(16))
        setBackgroundColor(panel)
        addView(text("SIMULATED • NO REAL ORDERS", 11, green, true))
        addView(text("Demo starting balance: ₹1,00,000. Enter prices manually; these are not live quotes.", 12, muted, false).withTop(6))
        addView(balanceText.withTop(12))
        addView(text("NEW PAPER TRADE", 12, muted, true).withTop(16))
        addView(priceInput.withTop(8))
        addView(qtyInput.withTop(8))
        val actions = LinearLayout(context).apply { orientation = HORIZONTAL }
        actions.addView(actionButton("BUY", green) { open("BUY") }, LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(6) })
        actions.addView(actionButton("SELL", red) { open("SELL") }, LayoutParams(0, dp(44), 1f).apply { leftMargin = dp(6) })
        addView(actions.withTop(8))
        addView(text("OPEN POSITION", 12, muted, true).withTop(16))
        addView(positionText.withTop(6))
        addView(text("CLOSE POSITION", 12, muted, true).withTop(14))
        addView(exitInput.withTop(8))
        addView(actionButton("CLOSE AT ENTERED PRICE", Color.WHITE) { closePosition() }.withTop(8))
        addView(resultText.withTop(8))
        addView(text("CLOSED TRADE HISTORY", 12, muted, true).withTop(16))
        addView(historyText.withTop(6))
        refresh()
    }

    private fun open(side: String) {
        if (prefs.contains("position")) {
            resultText.text = "Only one open paper position is allowed. Close it first."
            return
        }
        val price = priceInput.number()
        val qty = qtyInput.text.toString().trim().toIntOrNull()
        if (price == null || price <= 0.0 || qty == null || qty <= 0) {
            resultText.text = "Enter a valid price and whole-number quantity."
            return
        }
        if (price * qty > balance()) {
            resultText.text = "Insufficient demo balance for this simulated position."
            return
        }
        val position = JSONObject().put("side", side).put("entry", price).put("qty", qty)
        prefs.edit().putString("position", position.toString()).apply()
        resultText.text = side + " paper position opened. No broker order was sent."
        refresh()
    }

    private fun closePosition() {
        val raw = prefs.getString("position", null)
        if (raw == null) {
            resultText.text = "There is no open paper position."
            return
        }
        val exit = exitInput.number()
        if (exit == null || exit <= 0.0) {
            resultText.text = "Enter a valid simulated exit price."
            return
        }
        val p = JSONObject(raw)
        val side = p.getString("side")
        val entry = p.getDouble("entry")
        val qty = p.getInt("qty")
        val pnl = (exit - entry) * qty * if (side == "BUY") 1 else -1
        val history = JSONArray(prefs.getString("history", "[]"))
        history.put(JSONObject().put("side", side).put("entry", entry).put("exit", exit).put("qty", qty).put("pnl", pnl))
        prefs.edit().remove("position").putString("history", history.toString())
            .putFloat("realized", (realized() + pnl).toFloat()).apply()
        resultText.text = "Paper trade closed • P&L: " + money(pnl)
        refresh()
    }

    private fun refresh() {
        balanceText.text = "Available demo balance: " + money(balance())
        val raw = prefs.getString("position", null)
        positionText.text = if (raw == null) "No open position" else {
            val p = JSONObject(raw)
            p.getString("side") + " • Entry " + money(p.getDouble("entry")) + " • Qty " + p.getInt("qty")
        }
        val history = JSONArray(prefs.getString("history", "[]"))
        historyText.text = if (history.length() == 0) "No closed paper trades yet." else {
            (0 until history.length()).toList().takeLast(5).reversed().joinToString("\n") { i ->
                val h = history.getJSONObject(i)
                h.getString("side") + " " + h.getInt("qty") + " • " + money(h.getDouble("entry")) +
                    " → " + money(h.getDouble("exit")) + " • " + money(h.getDouble("pnl"))
            }
        }
    }

    private fun balance(): Double = 100000.0 + realized()
    private fun realized(): Double = prefs.getFloat("realized", 0f).toDouble()
    private fun money(value: Double) = String.format(Locale.US, "₹%,.2f", value)

    private fun input(hintText: String, integer: Boolean = false) = EditText(context).apply {
        hint = hintText
        setHintTextColor(muted)
        setTextColor(Color.WHITE)
        textSize = 14f
        inputType = if (integer) InputType.TYPE_CLASS_NUMBER else InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_FLAG_DECIMAL
        setPadding(dp(12), dp(8), dp(12), dp(8))
        setBackgroundColor(Color.rgb(38, 51, 73))
        layoutParams = LayoutParams(-1, dp(48))
    }

    private fun EditText.number(): Double? = text.toString().trim().toDoubleOrNull()

    private fun text(value: String, size: Int, color: Int, bold: Boolean) = TextView(context).apply {
        text = value
        textSize = size.toFloat()
        setTextColor(color)
        if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
    }

    private fun actionButton(title: String, color: Int, action: () -> Unit) = Button(context).apply {
        text = title
        textSize = 12f
        setTextColor(if (color == Color.WHITE) Color.BLACK else Color.rgb(12, 18, 32))
        setBackgroundColor(color)
        setOnClickListener { action() }
    }

    private fun View.withTop(value: Int): View {
        layoutParams = LayoutParams(-1, if (this is EditText) dp(48) else LayoutParams.WRAP_CONTENT).apply { topMargin = dp(value) }
        return this
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
