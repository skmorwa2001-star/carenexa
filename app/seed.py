"""Create the database and the first accounts.

Run once from the project folder:
    python -m app.seed

Passwords are generated randomly and printed once. Change them after first sign-in.
Patient data is fictional.
"""
import secrets

from app import db, security

PATIENTS = [
    # id, name, age, room, bp, hr, spo2, adherence, status
    (1, "Margaret Ellis", 78, "Maple House, Room 12", "128/82", 72, 97, 86, "stable"),
    (2, "Harold Brooks", 81, "Maple House, Room 4", "146/90", 84, 94, 61, "review"),
    (3, "Ruth Okafor", 74, "Cedar House, Room 7", "118/76", 66, 98, 94, "stable"),
]

MEDS = [
    # patient_id, name, time, taken
    (1, "Lisinopril 10 mg", "8:00 AM", 1),
    (1, "Metformin 500 mg", "12:00 PM", 0),
    (1, "Atorvastatin 20 mg", "8:00 PM", 0),
    (2, "Amlodipine 5 mg", "9:00 AM", 1),
    (2, "Metformin 500 mg", "8:00 PM", 0),
    (3, "Levothyroxine 50 mcg", "7:00 AM", 1),
]

TASKS = [
    # patient_id, text, done
    (1, "Morning check-in", 1),
    (1, "Help with breakfast", 1),
    (1, "Blood pressure reading", 0),
    (1, "Afternoon walk (15 minutes)", 0),
    (1, "Evening medicine reminder", 0),
    (2, "Blood pressure reading", 0),
    (2, "Evening medicine reminder", 0),
    (3, "Morning check-in", 1),
    (3, "Afternoon walk (15 minutes)", 0),
]

USERS = [
    # username, role, full name, assigned patient ids
    ("margaret", "senior", "Margaret Ellis", [1]),
    ("sarah", "family", "Sarah Ellis", [1]),
    ("priya", "caretaker", "Priya Nair", [1, 2]),
    ("dr_patel", "doctor", "Dr. Anand Patel", [1, 2, 3]),
]


def seed(passwords: dict[str, str] | None = None) -> dict[str, str]:
    """Create everything if the database is empty. Returns generated passwords.

    Pass `passwords` to set specific passwords (used by tests). Returns {} if
    accounts already exist, so running it twice changes nothing.
    """
    passwords = dict(passwords or {})
    db.init_db()
    conn = db.connect()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            return {}

        conn.executemany(
            "INSERT INTO patients (id, name, age, room, bp, hr, spo2, adherence, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            PATIENTS,
        )
        conn.executemany("INSERT INTO meds (patient_id, name, time_label, taken) VALUES (?, ?, ?, ?)", MEDS)
        conn.executemany("INSERT INTO tasks (patient_id, text, done) VALUES (?, ?, ?)", TASKS)

        generated: dict[str, str] = {}
        for username, role, full_name, patient_ids in USERS:
            password = passwords.get(username)
            if password is None:
                password = secrets.token_urlsafe(12)
                generated[username] = password
            cur = conn.execute(
                "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
                (username, security.hash_password(password), full_name, role),
            )
            conn.executemany(
                "INSERT INTO user_patients (user_id, patient_id) VALUES (?, ?)",
                [(cur.lastrowid, pid) for pid in patient_ids],
            )
        conn.commit()
        return generated
    finally:
        conn.close()


def main() -> None:
    generated = seed()
    if not generated:
        print("Already set up. Nothing was changed.")
        return
    print("CareNexa accounts created. Passwords are shown only once:\n")
    for username, password in generated.items():
        role = next(r for u, r, _, _ in USERS if u == username)
        print(f"  {role:<10} {username:<10} {password}")
    print("\nSign in and change these passwords before anyone else uses the system.")
    print("Demo sign-in buttons appear only when the server runs with CARENEXA_DEMO=1.")


if __name__ == "__main__":
    main()
