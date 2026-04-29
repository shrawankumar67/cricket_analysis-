import websocket
import json
import mysql.connector

# -------------------------
# MySQL Connection
# -------------------------
db = mysql.connector.connect(
    host="localhost",
    user="shrawan",
    password="sql@12345",
    database="market_data"
)

cursor = db.cursor()
print("Connected to MySQL database", db)

# -------------------------
# WebSocket Message Handler
# -------------------------
def on_message(ws, message):
    data = json.loads(message)

    symbol = data['s']
    price = float(data['p'])
    quantity = float(data['q'])
    trade_time = data['T']

    print(symbol, price, quantity)

    sql = """
    INSERT INTO btc_trades (symbol, price, quantity, trade_time)
    VALUES (%s, %s, %s, %s)
    """

    values = (symbol, price, quantity, trade_time)

    cursor.execute(sql, values)
    db.commit()

    # print("Received message:=== ", message)


# -------------------------
# Connection Open Event
# -------------------------
def on_open(ws):
    print("Connected to WebSocket")


# -------------------------
# Start WebSocket
# -------------------------
socket = "wss://stream.binance.com:9443/ws/btcusdt@trade"

ws = websocket.WebSocketApp(
    socket,
    on_message=on_message
)

ws.on_open = on_open

ws.run_forever()
