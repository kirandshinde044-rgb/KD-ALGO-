package com.kdalgo.app

import android.content.Context
import android.graphics.Color
import android.text.InputType
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Dhan credentials are encrypted locally; sent only over HTTPS to KD ALGO backend. */
class DhanSettingsView(context: Context) : LinearLayout(context) {
    private val muted = Color.rgb(165, 178, 198)
    private val clientId = EditText(context).apply {
        hint = "Dhan Client ID"; setTextColor(Color.WHITE); setHintTextColor(muted)
        textSize = 14f; setSingleLine(true); setPadding(dp(12), dp(8), dp(12), dp(8))
        setBackgroundColor(Color.rgb(38, 51, 73))
    }
    private val token = EditText(context).apply {
        hint = "Dhan Access Token"; setTextColor(Color.WHITE); setHintTextColor(muted)
        textSize = 14f; setSingleLine(true)
        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        setPadding(dp(12), dp(8), dp(12), dp(8)); setBackgroundColor(Color.rgb(38, 51, 73))
    }
    private val message = TextView(context).apply {
        text = "Credentials are encrypted on this phone and sent only over HTTPS."
        setTextColor(muted); textSize = 12f
    }

    init {
        orientation = VERTICAL; setPadding(dp(14), dp(14), dp(14), dp(14))
        setBackgroundColor(Color.rgb(24, 34, 54))
        addView(TextView(context).apply {
            text = "DHAN API CONNECTION"; setTextColor(Color.WHITE); textSize = 15f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
        })
        CredentialStore.load(context)?.let {
            clientId.setText(it.first)
            token.hint = "Access Token saved • paste a new token to replace"
        }
        addView(clientId, LayoutParams(-1, dp(46)).apply { topMargin = dp(10) })
        addView(token, LayoutParams(-1, dp(46)).apply { topMargin = dp(8) })
        addView(Button(context).apply {
            text = "SAVE API DETAILS & TEST CONNECTION"
            setOnClickListener { saveAndTest() }
        }, LayoutParams(-1, dp(48)).apply { topMargin = dp(8) })
        addView(Button(context).apply {
            text = "CLEAR SAVED API DETAILS"
            setOnClickListener {
                CredentialStore.clear(context); clientId.text.clear(); token.text.clear()
                message.text = "Saved Dhan credentials cleared from this phone."
            }
        }, LayoutParams(-1, dp(44)).apply { topMargin = dp(6) })
        addView(message, LayoutParams(-1, -2).apply { topMargin = dp(10) })
    }

    private fun saveAndTest() {
        val id = clientId.text.toString().trim()
        val access = token.text.toString().trim().ifBlank { CredentialStore.load(context)?.second.orEmpty() }
        if (id.isBlank() || access.isBlank()) {
            message.text = "Enter both Dhan Client ID and Access Token."; return
        }
        try {
            CredentialStore.save(context, id, access); token.text.clear()
            message.text = "Credentials saved securely. Testing backend..."
        } catch (e: Exception) {
            message.text = e.message ?: "Could not securely save credentials."; return
        }
        Thread {
            try {
                val conn = (URL("https://kd-algo-api-uya5.onrender.com/v1/test-connection").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"; connectTimeout = 20000; readTimeout = 30000
                    setRequestProperty("X-Dhan-Client-Id", id)
                    setRequestProperty("X-Dhan-Access-Token", access)
                }
                val code = conn.responseCode
                val body = (if (code in 200..299) conn.inputStream else conn.errorStream)
                    ?.bufferedReader()?.use { it.readText() }.orEmpty()
                conn.disconnect()
                val json = runCatching { JSONObject(body) }.getOrNull()
                val result = if (code == 200) {
                    "Dhan connection: " + json?.optString("connection", "UNKNOWN") +
                        "\n" + json?.optString("message", "")
                } else "Backend test returned HTTP $code. Check API details and backend setup."
                post { message.text = result }
            } catch (e: Exception) {
                post { message.text = "Saved securely, but test failed: " + (e.message ?: "network error") }
            }
        }.start()
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()
}
