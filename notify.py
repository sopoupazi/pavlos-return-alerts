import firebase_admin
from firebase_admin import credentials, firestore, messaging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

firebase_admin.initialize_app(
    credentials.ApplicationDefault(),
    {"projectId": "pavlos-rent-a-car"}
)

db = firestore.client()
tz = ZoneInfo("Asia/Nicosia")
now = datetime.now(tz)

tokens = []
for doc in db.collection("notificationTokens").stream():
    token = doc.to_dict().get("token")
    if token and token not in tokens:
        tokens.append(token)

print("Βρέθηκαν συσκευές:", len(tokens))

for booking in db.collection("bookings").stream():
    data = booking.to_dict()
    ret = data.get("ret")

    if not ret:
        continue

    try:
        return_time = datetime.fromisoformat(ret)
        if return_time.tzinfo is None:
            return_time = return_time.replace(tzinfo=tz)
        else:
            return_time = return_time.astimezone(tz)
    except (ValueError, TypeError):
        continue

    reminder_time = return_time - timedelta(minutes=60)

    if not (now - timedelta(minutes=10) <= reminder_time <= now):
        continue

    log_id = booking.id + "_" + ret.replace(":", "-")
    log = db.collection("notificationLogs").document(log_id)

    if log.get().exists:
        continue

    sent = False
    for token in tokens:
        try:
            messaging.send(
                messaging.Message(
                    notification=messaging.Notification(
                        title="🚗 PAVLOS RENT A CAR",
                        body=f"Επιστροφή οχήματος σε 60 λεπτά: {data.get('car', '')}"
                    ),
                    token=token
                )
            )
            sent = True
        except Exception as e:
            print("Σφάλμα αποστολής:", e)

    if sent:
        log.set({"sentAt": firestore.SERVER_TIMESTAMP})
        print("Στάλθηκε ειδοποίηση:", data.get("car", ""))

print("Ο έλεγχος ολοκληρώθηκε.")
