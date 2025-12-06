import sqlite3
import secrets
import random
from faker import Faker
from datetime import datetime, timedelta

# --- Konfiguracja ---
DB_FILE = 'chathr_db_v2.sqlite'
LICZBA_PRACOWNIKOW = 100
fake = Faker('pl_PL') # Polski zestaw danych

# --- 1. Schemat SQL 
SQL_SCHEMA_AND_CLEANUP = """
DROP TABLE IF EXISTS Zasoby_IT;
DROP TABLE IF EXISTS Szkolenia_Pracownikow;
DROP TABLE IF EXISTS Historia_HR;
DROP TABLE IF EXISTS Wynagrodzenia_i_Benefity;
DROP TABLE IF EXISTS Dane_HR;
DROP TABLE IF EXISTS Umowy;
DROP TABLE IF EXISTS Pracownicy;
DROP TABLE IF EXISTS Dzialy;
DROP TABLE IF EXISTS Stanowiska;

-- Tabela Stanowiska
CREATE TABLE Stanowiska (
    id_stanowiska INTEGER PRIMARY KEY,
    nazwa_stanowiska TEXT NOT NULL UNIQUE
);

-- Tabela Dzialy
CREATE TABLE Dzialy (
    id_dzialu INTEGER PRIMARY KEY,
    nazwa_dzialu TEXT NOT NULL UNIQUE,
    id_menedzera_dzialu INTEGER,
    email_dzialu TEXT
);

-- Tabela Pracownicy (dane podstawowe)
CREATE TABLE Pracownicy (
    id_pracownika INTEGER PRIMARY KEY,
    klucz_dostepu TEXT NOT NULL UNIQUE,
    imie TEXT NOT NULL,
    nazwisko TEXT NOT NULL,
    email TEXT UNIQUE,
    id_dzialu INTEGER NOT NULL,
    id_stanowiska INTEGER NOT NULL,
    status_zatrudnienia TEXT NOT NULL DEFAULT 'Aktywny',
    id_menedzera INTEGER,
    data_zatrudnienia DATE NOT NULL
);

-- Tabela Umowy
CREATE TABLE Umowy (
    id_umowy INTEGER PRIMARY KEY,
    id_pracownika INTEGER NOT NULL,
    typ_umowy TEXT NOT NULL,
    etap_zatrudnienia TEXT,
    data_poczatku DATE NOT NULL,
    data_konca DATE
);

-- Tabela Dane_HR
CREATE TABLE Dane_HR (
    id_dane_hr INTEGER PRIMARY KEY,
    id_pracownika INTEGER NOT NULL UNIQUE,
    urlop_wykorzystany INTEGER NOT NULL DEFAULT 0,
    urlop_pozostaly INTEGER NOT NULL,
    nadgodziny_suma_h REAL NOT NULL DEFAULT 0.0,
    bank_godzin REAL NOT NULL DEFAULT 0.0
);

-- Tabela Wynagrodzenia_i_Benefity
CREATE TABLE Wynagrodzenia_i_Benefity (
    id_wynagrodzenia INTEGER PRIMARY KEY,
    id_pracownika INTEGER NOT NULL,
    pensja_podstawowa REAL,
    stawka_godzinowa REAL,
    pakiet_benefitow TEXT,
    dodatek_funkcyjny REAL DEFAULT 0.0,
    data_obowiazywania DATE NOT NULL
);

-- Tabela Historia_HR
CREATE TABLE Historia_HR (
    id_historii INTEGER PRIMARY KEY,
    id_pracownika INTEGER NOT NULL,
    typ_zdarzenia TEXT NOT NULL,
    opis_zdarzenia TEXT,
    data_zdarzenia DATETIME NOT NULL
);

-- Tabela Szkolenia_Pracownikow
CREATE TABLE Szkolenia_Pracownikow (
    id_szkolenia_prac INTEGER PRIMARY KEY,
    id_pracownika INTEGER NOT NULL,
    nazwa_szkolenia TEXT NOT NULL,
    data_ukonczenia DATE,
    wymagana_data DATE,
    status TEXT NOT NULL
);

-- Tabela Zasoby_IT
CREATE TABLE Zasoby_IT (
    id_zasobu INTEGER PRIMARY KEY,
    id_pracownika INTEGER NOT NULL,
    typ_zasobu TEXT NOT NULL,
    model TEXT,
    nr_inwentarzowy TEXT UNIQUE NOT NULL,
    data_przypisania DATE
);
"""

# --- 2. Dane statyczne
LISTA_STANOWISK = ['Młodszy Specjalista', 'Specjalista', 'Starszy Specjalista', 'Analityk', 'Menedżer']
LISTA_DZIALOW = ['IT', 'HR', 'Księgowość', 'Sprzedaż', 'Marketing']
LISTA_UMOW = ['Umowa o pracę', 'Umowa zlecenie', 'B2B']
LISTA_BENEFITOW = ['Standard', 'Premium', 'Brak']
LISTA_SZKOLEN = ['RODO 2024', 'Bezpieczeństwo IT', 'Komunikacja', 'Zarządzanie Czasem']
LISTA_ZASOBOW = ['Laptop', 'Telefon', 'Monitor', 'Tablet']
LISTA_ZDARZEN = ['Podwyżka', 'Nagana', 'Szkolenie - ukończone', 'Szkolenie - wymagane', 'Ocena pracy']
LISTA_OCEN_ROCZNYCH = ['Wzorowa', 'Dobra', 'Zadowalająca', 'Wymaga poprawy']

# --- 3. Główna funkcja populująca ---

def populuj_historie_hr(cursor, pracownicy_ids, stanowiska_map):
    """Generuje losowe zdarzenia historii dla każdego pracownika."""
    now = datetime.now()
    for p_id in pracownicy_ids:
        # A. Wpis o ZATRUDNIENIU (powinien być zawsze)
        cursor.execute("SELECT data_zatrudnienia, id_stanowiska FROM Pracownicy WHERE id_pracownika = ?", (p_id,))
        data_zatrudnienia_str, id_stanowiska = cursor.fetchone()
        data_zatrudnienia = datetime.strptime(data_zatrudnienia_str, '%Y-%m-%d')
        
        # 1. Zdarzenie zatrudnienia
        cursor.execute("""
        INSERT INTO Historia_HR (id_pracownika, typ_zdarzenia, opis_zdarzenia, data_zdarzenia)
        VALUES (?, ?, ?, ?)
        """, (p_id, 'Zatrudnienie', f"Rozpoczęcie pracy na stanowisku: {stanowiska_map[id_stanowiska]}", data_zatrudnienia.date()))

        # B. Losowe zdarzenia (od 1 do 5)
        num_zdarzen = random.randint(1, 5)
        for _ in range(num_zdarzen):
            typ = random.choice(LISTA_ZDARZEN)
            opis = ""
            
            # Losowa data zdarzenia między zatrudnieniem a teraz
            max_delta = (now - data_zatrudnienia).days
            if max_delta > 0:
                data_zdarzenia = data_zatrudnienia + timedelta(days=random.randint(1, max_delta))
            else:
                data_zdarzenia = now.date() 

            if typ == 'Podwyżka':
                kwota_podwyzki = round(random.uniform(200, 1500), 2)
                opis = f"Przyznano podwyżkę. Wzrost wynagrodzenia o {kwota_podwyzki} PLN."
            elif typ == 'Nagana':
                opis = random.choice(['Za spóźnienia', 'Za nieprzestrzeganie procedur bezpieczeństwa', 'Za błędy w projekcie'])
            elif typ == 'Szkolenie - ukończone':
                nazwa_szkolenia = random.choice(LISTA_SZKOLEN)
                opis = f"Ukończono szkolenie: {nazwa_szkolenia}."
            elif typ == 'Szkolenie - wymagane':
                nazwa_szkolenia = random.choice(LISTA_SZKOLEN)
                opis = f"Wymagane ukończenie szkolenia: {nazwa_szkolenia}."
            elif typ == 'Ocena pracy':
                ocena = random.choices(LISTA_OCEN_ROCZNYCH, weights=[0.2, 0.5, 0.2, 0.1], k=1)[0]
                opis = f"Otrzymano ocenę śródokresową: {ocena}."


            cursor.execute("""
            INSERT INTO Historia_HR (id_pracownika, typ_zdarzenia, opis_zdarzenia, data_zdarzenia)
            VALUES (?, ?, ?, ?)
            """, (p_id, typ, opis, data_zdarzenia.date()))
    
    print(f"✅ Wypełniono tabelę Historia_HR.")

def populuj_baze_danych(db_name, num_pracownikow):
    conn = None
    try:
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

        # A. Oczyszczenie i utworzenie schematu
        cursor.executescript(SQL_SCHEMA_AND_CLEANUP)
        print("✅ Schemat bazy danych utworzony od nowa.")

        # B. 1. Populacja Stanowisk
        stanowiska_map = {}
        for i, nazwa in enumerate(LISTA_STANOWISK):
            cursor.execute("INSERT INTO Stanowiska (id_stanowiska, nazwa_stanowiska) VALUES (?, ?)", (i + 1, nazwa))
            stanowiska_map[i + 1] = nazwa 
        
        # B. 2. Populacja Działów
        dzialy_map = {}
        for i, nazwa in enumerate(LISTA_DZIALOW):
            cursor.execute("INSERT INTO Dzialy (id_dzialu, nazwa_dzialu, email_dzialu) VALUES (?, ?, ?)", 
                           (i + 1, nazwa, f"{nazwa.lower()}@example.com"))
            dzialy_map[nazwa] = i + 1

        # C. Populacja Pracowników
        pracownicy_ids = []
        pracownicy_umowy = {} # Słownik do przechowywania typu umowy dla każdego pracownika
        
        for i in range(num_pracownikow):
            imie = fake.first_name()
            nazwisko = fake.last_name()
            id_dzialu = random.choice(list(dzialy_map.values()))
            id_stanowiska = random.choice(list(stanowiska_map.keys()))
            nazwa_stanowiska = stanowiska_map[id_stanowiska] 
            data_zatrudnienia = fake.date_between(start_date='-5y', end_date='today')
            
            klucz_dostepu = f"{imie[0].upper()}{nazwisko[0].upper()}{secrets.randbelow(1000000):06d}"
            email = f"{imie.lower()}.{nazwisko.lower()}@example.com"
            
            cursor.execute(""" 
            INSERT INTO Pracownicy (imie, nazwisko, klucz_dostepu, email, id_dzialu, id_stanowiska, data_zatrudnienia) 
            VALUES (?, ?, ?, ?, ?, ?, ?) 
            """, (imie, nazwisko, klucz_dostepu, email, 
                  id_dzialu, id_stanowiska, data_zatrudnienia))
            
            p_id = cursor.lastrowid
            pracownicy_ids.append(p_id)
            
            # Losowanie typu umowy PRZED tworzeniem rekordu Wynagrodzenia
            typ_umowy = random.choices(LISTA_UMOW, weights=[0.7, 0.15, 0.15], k=1)[0]
            pracownicy_umowy[p_id] = typ_umowy 
            
            # --- Umowy 
            data_startu = fake.date_between(start_date='-4y', end_date='-1y')
            data_konca = fake.date_between(start_date=data_startu, end_date='today') if random.random() < 0.5 and typ_umowy != 'Umowa o pracę' else None
            
            etap_zatrudnienia = random.choices(['Pełny etat', 'Pół etatu'], weights=[0.85, 0.15], k=1)[0]
            cursor.execute("""
            INSERT INTO Umowy (id_pracownika, typ_umowy, etap_zatrudnienia, data_poczatku, data_konca)
            VALUES (?, ?, ?, ?, ?)
            """, (p_id, typ_umowy, etap_zatrudnienia, data_startu, data_konca))


        print(f"✅ Dodano {len(pracownicy_ids)} rekordów Pracowników i Umów.")

        # D. Aktualizacja Menedżerów Działów i Przełożonych Pracowników
        num_dzialow = len(LISTA_DZIALOW)
        if len(pracownicy_ids) >= num_dzialow:
            dostepne_menedzerowie = random.sample(pracownicy_ids, num_dzialow)
            for i, id_dzialu in enumerate(dzialy_map.values()):
                id_menedzera = dostepne_menedzerowie[i]
                cursor.execute("UPDATE Dzialy SET id_menedzera_dzialu = ? WHERE id_dzialu = ?", (id_menedzera, id_dzialu))
                cursor.execute("UPDATE Pracownicy SET id_menedzera = ? WHERE id_dzialu = ? AND id_pracownika != ?", 
                               (id_menedzera, id_dzialu, id_menedzera))
            print("✅ Zaktualizowano menedżerów działów i przełożonych.")
        else:
            print("⚠️ Za mało pracowników, aby obsadzić wszystkie stanowiska menedżerskie działów. Pominięto aktualizację menedżerów.")

        # E. Populacja pozostałych tabel (pętle po pracownikach)
        for p_id in pracownicy_ids:
            typ_umowy = pracownicy_umowy[p_id] # Pobieramy typ umowy

            # --- Dane_HR ---
            urlop_wykorzystany = random.randint(0, 26)
            urlop_pozostaly = max(0, 26 - urlop_wykorzystany)

            # Tylko ~10% pracowników ma nadgodziny
            if random.random() < 0.1:
                nadgodziny_suma_h = round(random.uniform(5, 80), 1)
                bank_godzin = round(random.uniform(0, nadgodziny_suma_h), 1)
            else:
                nadgodziny_suma_h = 0.0
                bank_godzin = 0.0

            cursor.execute("""
            INSERT INTO Dane_HR (id_pracownika, urlop_wykorzystany, urlop_pozostaly, nadgodziny_suma_h, bank_godzin)
            VALUES (?, ?, ?, ?, ?)
            """, (p_id, urlop_wykorzystany, urlop_pozostaly, nadgodziny_suma_h, bank_godzin))
            
            # --- Wynagrodzenia_i_Benefity
            
            pensja_bazowa = None
            stawka_godzinowa = None
            
            if typ_umowy == 'Umowa o pracę':
                pensja_bazowa = round(random.uniform(4000, 15000), 2)
                
            elif typ_umowy in ['Umowa zlecenie', 'B2B']:
                stawka_godzinowa = round(random.uniform(40, 150), 2)

            data_pensji = datetime.now().date() - timedelta(days=random.randint(100, 700))
            
            # Wstawienie aktualnego wynagrodzenia/stawki
            cursor.execute("""
            INSERT INTO Wynagrodzenia_i_Benefity (id_pracownika, pensja_podstawowa, stawka_godzinowa, pakiet_benefitow, dodatek_funkcyjny, data_obowiazywania)
            VALUES (?, ?, ?, ?, ?, ?)
            """, (p_id, pensja_bazowa, stawka_godzinowa, random.choice(LISTA_BENEFITOW), 0.0, data_pensji))
            
            # Opcjonalnie: wstawienie poprzedniego wynagrodzenia
            if random.random() < 0.3:
                poprzednia_pensja_bazowa = None
                poprzednia_stawka_godzinowa = None
                
                if pensja_bazowa is not None:
                    poprzednia_pensja_bazowa = round(pensja_bazowa * random.uniform(0.8, 0.95), 2)
                elif stawka_godzinowa is not None:
                    poprzednia_stawka_godzinowa = round(stawka_godzinowa * random.uniform(0.8, 0.95), 2)
                
                cursor.execute("""
                INSERT INTO Wynagrodzenia_i_Benefity (id_pracownika, pensja_podstawowa, stawka_godzinowa, pakiet_benefitow, dodatek_funkcyjny, data_obowiazywania)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (p_id, poprzednia_pensja_bazowa, poprzednia_stawka_godzinowa, random.choice(LISTA_BENEFITOW), 0.0, data_pensji - timedelta(days=365)))

            
            
            # --- Szkolenia_Pracownikow ---
            for szkolenie in random.sample(LISTA_SZKOLEN, random.randint(1, 3)):
                status = random.choice(['Ukończone', 'Oczekujące'])
                data_ukonczenia = fake.date_between(start_date='-1y', end_date='today') if status == 'Ukończone' else None
                data_wymagana = fake.date_between(start_date='-60d', end_date='+60d')
                
                cursor.execute("""
                INSERT INTO Szkolenia_Pracownikow (id_pracownika, nazwa_szkolenia, data_ukonczenia, wymagana_data, status)
                VALUES (?, ?, ?, ?, ?)
                """, (p_id, szkolenie, data_ukonczenia, data_wymagana, status))
            
            # --- Zasoby_IT ---
            if random.random() > 0.1:
                typ_zasobu = random.choice(LISTA_ZASOBOW)
                cursor.execute("""
                INSERT INTO Zasoby_IT (id_pracownika, typ_zasobu, model, nr_inwentarzowy, data_przypisania)
                VALUES (?, ?, ?, ?, ?)
                """, (p_id, typ_zasobu, f"Model_{typ_zasobu}_{random.randint(10, 99)}", fake.unique.bothify(text='IT-####-??'), fake.date_between(start_date='-2y', end_date='-60d')))

        print("✅ Wszystkie tabele z danymi pracowniczymi zostały wypełnione.")

        # F. Populacja Historii_HR
        populuj_historie_hr(cursor, pracownicy_ids, stanowiska_map)

        conn.commit()
    except sqlite3.Error as e:
        print(f"❌ Wystąpił błąd SQLite: {e}")
    except Exception as e:
        print(f"❌ Wystąpił nieznany błąd: {e}")
    finally:
        if conn:
            conn.close()

# --- Uruchomienie funkcji ---
if __name__ == "__main__":
    print(f"Rozpoczynanie populacji bazy danych: {DB_FILE} z {LICZBA_PRACOWNIKOW} pracownikami...")
    populuj_baze_danych(DB_FILE, LICZBA_PRACOWNIKOW)
    print("\nProces zakończony. Plik bazy danych jest gotowy do użycia.")