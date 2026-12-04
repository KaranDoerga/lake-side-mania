import sqlite3

con = sqlite3.connect('db/database.db')
cur = con.cursor()

print("Reisplannen:")
cur.execute('SELECT * FROM reisplan')
for row in cur.fetchall():
    print(row)

print("\nReisplan-Attracties:")
cur.execute('SELECT * FROM reisplan_attractie')
for row in cur.fetchall():
    print(row)

con.close()