
import pandas as pd
import numpy as np


df = pd.read_csv('EURUSD.csv')

spread = 0.0001
risk = 0.0010

fast = "5min"
slow = "20min"

initial_capital = 10_000

df["candle_time"] = pd.to_datetime(df["candle_time"])

df = df.set_index("candle_time")

df["fast_ma"] = df["close"].rolling(5).mean()
df["slow_ma"] = df["close"].rolling(20).mean()

df["signal"] = 0

df.loc[df["fast_ma"] > df["slow_ma"], "signal"] = 1
df.loc[df["fast_ma"] < df["slow_ma"], "signal"] = -1

df["prev_signal"] = df["signal"].shift(1)

df["crossover"] = (
    (df["signal"] != df["prev_signal"])  &  (df["signal"] != 0 ) & (df["prev_signal"] != 0)
    )

df["long"] = df["crossover"] & (df["signal"] == 1)
df["short"] = df["crossover"]  &( df["signal"] == -1)

position = 0
entry = stop = tp = np.nan
entry_time = 0
exit_time = 0

positions =[]
entries = []
tps = []
stops = []
sl_hits = []
tp_hits = []
trades =[]

for i, row in df.iterrows():
    sl_hit = tp_hit = False
    pnl = 0

    #ENTRY
    if position == 0:
        if row["long"]:
            position = 1
            entry = row["close"] + spread /2
            # entry_time = row["candle_time"]
            stop = entry - risk
            tp = entry + (risk * 2)

        elif row["short"]:
            position = -1
            entry  = row["close"] - (spread/2)
            # entry_time = row["candle_time"]
            stop = entry + risk
            tp = entry - (risk * 2)


    #EXIT
    elif position == 1:
        if row["low"] <=  stop:
            sl_hit = True
            position = 0
            # exit_time = row["candle_time"]
            pnl =  (stop - entry)*100_000

            trades.append({
                # "entry_time": entry_time,
                # "exit_time": exit_time,
                "direction": "Buy",
                "entry_price": entry,
                "exit_price": stop if sl_hit else tp,
                "pnl": pnl
            })
            
        elif row["high"] >= tp:
            tp_hit = True
            position = 0
            # exit_time = row["candle_time"]
            pnl = (tp - entry) * 100_000

            trades.append({
                # "entry_time": entry_time,
                # "exit_time": exit_time,
                "direction": "Buy",
                "entry_price": entry,
                "exit_price": stop if sl_hit else tp,
                "pnl": pnl
            })

    elif position == -1:
        if row["high"] >= stop:
            sl_hit = True
            position = 0
            # exit_time = row["candle_time"]
            pnl = (entry - stop)* 100_000

            trades.append({
                # "entry_time": entry_time,
                # "exit_time": exit_time,
                "direction": "Sell",
                "entry_price": entry,
                "exit_price": stop if sl_hit else tp,
                "pnl": pnl
            })

        elif row["low"] <= tp:
            tp_hit = True
            position =0
            pnl = (entry - tp) * 100_000

            trades.append({
                # "entry_time": entry_time,
                # "exit_time": exit_time,
                "direction": "Sell",
                "entry_price": entry,
                "exit_price": stop if sl_hit else tp,
                "pnl": pnl
            })


    if position == 0:
        entry = stop = tp = np.nan



    


    positions.append(position)
    entries.append(entry)
    stops.append(stop)
    tps.append(tp)
    sl_hits.append(sl_hit)
    tp_hits.append(tp_hit)
    



df["position"] = positions
df["entry_price"] = entries
df["stop_loss"] = stops
df["take_profit"] = tps
df["sl_hit"] = sl_hits
df["tp_hit"] = tp_hits




# print(mean_fast)
print(df[[
    "high",
    "low",
    "close",
    "signal",
    "prev_signal",
    "crossover",
    "long",
    "short",
    "position",
    "entry_price",
    "stop_loss",
    "take_profit",
    "sl_hit",
    "tp_hit"
]].head(100).to_string())

trades_df = pd.DataFrame(trades)


trades_df["equity"] = initial_capital + trades_df["pnl"].cumsum()

print(trades_df)
