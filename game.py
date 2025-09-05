def start():
    print("Je staat in een open veld met een verharde pad naar links en een onverharde pad naar rechts. Wat doe je?")
    print("1: Verharde pad bewandelen")
    print("2: Onverharde pad trotseren")
    print("3: Terugtrekken (credits)")

    choice = input("> ")
    if choice == "1":
        return verharde_pad()
    elif choice == "2":
        return onverharde_pad()
    elif choice == "3":
        return credits()
    else:
        return start()
    
def verharde_pad():
    print("Je komt bij een verlaten huis. Het loopt dood.")
    print("Wat ga je doen?")
    print("1: Even pauzeren...")
    print("2: Terug gaan naar het begin")

    choice = input("> ")
    if choice == "1":
        return verharde_pad()
    elif choice == "2":
        return start()
    else:
        return verharde_pad()

def onverharde_pad():
    print("Je komt bij een diepe rivier. Het loopt dood.")
    print("Wat ga je doen?")
    print("1: Even diepgaand reflecteren...")
    print("2: Terug gaan naar het begin")

    choice = input("> ")
    if choice == "1":
        return onverharde_pad()
    elif choice == "2":
        return start()
    else:
        return onverharde_pad()

def credits():
    print("Dit spelletje is mede gemaakt door: ")
    print("Naam: ")
    print("Klas: ")
    print("Groep: ")
    
print("Welkom in de Text Adventure Game!")
start()