// KD ALGO XM MT5 DATA SENDER
// Read-only: sends XAUUSD/XAUEUR quotes and completed M5 candles to KD ALGO.
// It NEVER sends, modifies, or closes trading orders.

#property strict
#property version   "1.00"
#property description "KD ALGO read-only XM market data sender"

input string InpApiUrl = "https://kd-algo-api-uya5.onrender.com/v1/xm/ingest";
input string InpSecretToken = "PASTE_THE_SAME_KD_XM_INGEST_TOKEN_FROM_RENDER";
input string InpGoldSymbol = "XAUUSD";
input string InpEuroGoldSymbol = "XAUEUR";
input int InpTimerSeconds = 15;
input int InpCandlesToSend = 100;

string JsonEscape(string value)
{
   StringReplace(value, "\\", "\\\\");
   StringReplace(value, "\"", "\\\"");
   return value;
}

string BuildSymbolRow(string symbol)
{
   if(!SymbolSelect(symbol, true))
      return "";

   MqlTick tick;
   if(!SymbolInfoTick(symbol, tick) || tick.bid <= 0 || tick.ask <= 0)
      return "";

   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   int copied = CopyRates(symbol, PERIOD_M5, 1, InpCandlesToSend, rates);
   if(copied < 30)
      return "";

   int digits = (int)SymbolInfoInteger(symbol, SYMBOL_DIGITS);
   string row = "{\"symbol\":\"" + JsonEscape(symbol) + "\",";
   row += "\"bid\":" + DoubleToString(tick.bid, digits) + ",";
   row += "\"ask\":" + DoubleToString(tick.ask, digits) + ",";
   row += "\"candles\":[";

   // Array is series: send oldest completed candle first.
   for(int i = copied - 1; i >= 0; i--)
   {
      if(i != copied - 1) row += ",";
      row += "{";
      row += "\"timestamp\":\"" + TimeToString(rates[i].time, TIME_DATE|TIME_MINUTES) + "\",";
      row += "\"open\":" + DoubleToString(rates[i].open, digits) + ",";
      row += "\"high\":" + DoubleToString(rates[i].high, digits) + ",";
      row += "\"low\":" + DoubleToString(rates[i].low, digits) + ",";
      row += "\"close\":" + DoubleToString(rates[i].close, digits) + ",";
      row += "\"volume\":" + IntegerToString((long)rates[i].tick_volume);
      row += "}";
   }
   row += "]}";
   return row;
}

void SendMarketData()
{
   if(StringLen(InpSecretToken) < 16 || StringFind(InpSecretToken, "PASTE_") == 0)
   {
      Print("KD ALGO: Set InpSecretToken to the Render KD_XM_INGEST_TOKEN value.");
      return;
   }

   string gold = BuildSymbolRow(InpGoldSymbol);
   string euro = BuildSymbolRow(InpEuroGoldSymbol);
   if(gold == "" && euro == "")
   {
      Print("KD ALGO: No data. Check exact XM Market Watch symbol names and M5 history.");
      return;
   }

   string payload = "{\"symbols\":[";
   if(gold != "") payload += gold;
   if(gold != "" && euro != "") payload += ",";
   if(euro != "") payload += euro;
   payload += "]}";

   char data[];
   int size = StringToCharArray(payload, data, 0, WHOLE_ARRAY, CP_UTF8);
   if(size > 0) ArrayResize(data, size - 1);

   char result[];
   string resultHeaders;
   string headers = "Content-Type: application/json\r\nX-KD-XM-Token: " + InpSecretToken + "\r\n";
   ResetLastError();
   int status = WebRequest("POST", InpApiUrl, headers, 12000, data, result, resultHeaders);
   if(status == 200)
      Print("KD ALGO: XM data sent successfully. ", CharArrayToString(result));
   else
      Print("KD ALGO: Send failed. HTTP=", status, " error=", GetLastError(),
            ". Add https://kd-algo-api-uya5.onrender.com to MT5 WebRequest allowed URLs.");
}

int OnInit()
{
   if(InpTimerSeconds < 5) return INIT_PARAMETERS_INCORRECT;
   EventSetTimer(InpTimerSeconds);
   Print("KD ALGO XM Sender started. Read-only mode; no trading functions are used.");
   SendMarketData();
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   EventKillTimer();
}

void OnTimer()
{
   SendMarketData();
}

void OnTick()
{
   // Intentionally empty. Data transmission is timer-driven.
}
