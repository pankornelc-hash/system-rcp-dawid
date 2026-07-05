import streamlit as st
import pandas as pd
import datetime
import io

# --- KONFIGURACJA STRONY ---
st.set_page_config(page_title="System czasu pracy dla dawida", layout="wide")

# --- INICJALIZACJA BAZY DANYCH ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'current_user' not in st.session_state:
    st.session_state['current_user'] = None
if 'user_role' not in st.session_state:
    st.session_state['user_role'] = None

# Słownik z danymi logowania
if 'users' not in st.session_state:
    st.session_state['users'] = {
        "dawidmacholl": {"password": "admin", "role": "Administrator"},
        "kierownik": {"password": "123", "role": "Kierownik"}
    }

if 'employees' not in st.session_state:
    st.session_state['employees'] = []

if 'positions' not in st.session_state:
    st.session_state['positions'] = []

if 'projects' not in st.session_state:
    st.session_state['projects'] = []

if 'rcp_data' not in st.session_state:
    st.session_state['rcp_data'] = pd.DataFrame(columns=["Pracownik", "Stanowisko", "Projekt", "Data", "Czas (h)", "Opis zadań"])

# --- FUNKCJA LOGOWANIA ---
def login():
    st.title("Logowanie do systemu")
    st.markdown("Wprowadź dane uwierzytelniające, aby uzyskać dostęp.")
    
    with st.form("login_form"):
        username = st.text_input("Nazwa użytkownika")
        password = st.text_input("Hasło", type="password")
        submit = st.form_submit_button("Zaloguj")
        
        if submit:
            if username in st.session_state['users'] and st.session_state['users'][username]['password'] == password:
                st.session_state['logged_in'] = True
                st.session_state['current_user'] = username
                st.session_state['user_role'] = st.session_state['users'][username]['role']
                st.rerun()
            else:
                st.error("Wprowadzono niepoprawny login lub hasło.")

# --- GŁÓWNA APLIKACJA ---
def main_app():
    # Pasek boczny zredukowany do informacji o sesji i wylogowania
    with st.sidebar:
        st.subheader("Informacje o sesji")
        st.write(f"Użytkownik: {st.session_state['current_user']}")
        st.write(f"Rola: {st.session_state['user_role']}")
        if st.button("Wyloguj", use_container_width=True):
            st.session_state['logged_in'] = False
            st.session_state['current_user'] = None
            st.session_state['user_role'] = None
            st.rerun()

    st.title("System czasu pracy dla dawida")
    
    # Tworzenie głównych zakładek
    tabs = st.tabs([
        "Rejestracja Czasu", 
        "Widok Miesięczny", 
        "Analiza Danych", 
        "Raporty Excel",
        "Pracownicy",
        "Stanowiska",
        "Projekty",
        "Administratorzy"
    ])

    # ZAKŁADKA 1: Rejestracja Czasu
    with tabs[0]:
        st.header("Wprowadzanie czasu pracy")
        
        if not st.session_state['employees'] or not st.session_state['positions'] or not st.session_state['projects']:
            st.warning("Brak danych w systemie. Przejdź do odpowiednich zakładek, aby dodać pracowników, stanowiska oraz projekty.")
        else:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                selected_emp = st.selectbox("Pracownik", st.session_state['employees'])
                selected_pos = st.selectbox("Stanowisko", st.session_state['positions'])
            
            with col2:
                selected_proj = st.selectbox("Projekt", st.session_state['projects'])
                hours = st.number_input("Czas pracy (h)", min_value=0.5, step=0.5, max_value=24.0, value=8.0)
                
            with col3:
                date = st.date_input("Data wykonania", datetime.date.today())
                description = st.text_input("Opis zadań (opcjonalnie)")
                
            if st.button("Zapisz czas pracy", type="primary"):
                new_entry = pd.DataFrame([{
                    "Pracownik": selected_emp,
                    "Stanowisko": selected_pos,
                    "Projekt": selected_proj,
                    "Data": date,
                    "Czas (h)": hours,
                    "Opis zadań": description
                }])
                st.session_state['rcp_data'] = pd.concat([st.session_state['rcp_data'], new_entry], ignore_index=True)
                st.success("Dane zostały poprawnie zapisane w systemie.")

    # ZAKŁADKA 2: Widok Miesięczny
    with tabs[1]:
        st.header("Ewidencja czasu pracy - Widok miesięczny")
        df_monthly = st.session_state['rcp_data'].copy()
        
        if not df_monthly.empty:
            df_monthly['Data'] = pd.to_datetime(df_monthly['Data'])
            df_monthly['Miesiąc'] = df_monthly['Data'].dt.to_period('M').astype(str)
            
            available_months = sorted(df_monthly['Miesiąc'].unique(), reverse=True)
            selected_month = st.selectbox("Wybierz okres rozliczeniowy", available_months)
            
            filtered_df = df_monthly[df_monthly['Miesiąc'] == selected_month].drop(columns=['Miesiąc'])
            filtered_df['Data'] = filtered_df['Data'].dt.date
            st.dataframe(filtered_df, use_container_width=True)
        else:
            st.info("Brak zarejestrowanych danych czasu pracy.")

    # ZAKŁADKA 3: Analiza Danych (Czas rzeczywisty)
    with tabs[2]:
        st.header("Podsumowanie analityczne")
        df_live = st.session_state['rcp_data']
        
        if not df_live.empty:
            c1, c2, c3 = st.columns(3)
            c1.metric("Łączna liczba godzin", f"{df_live['Czas (h)'].sum()} h")
            c2.metric("Liczba aktywnych pracowników", len(df_live['Pracownik'].unique()))
            c3.metric("Liczba aktywnych projektów", len(df_live['Projekt'].unique()))
            
            st.markdown("---")
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                st.write("Suma godzin według pracowników")
                st.bar_chart(df_live.groupby("Pracownik")["Czas (h)"].sum())
                
            with col_chart2:
                st.write("Suma godzin według projektów")
                st.bar_chart(df_live.groupby("Projekt")["Czas (h)"].sum())
        else:
            st.info("Brak wystarczających danych do wygenerowania wykresów.")

    # ZAKŁADKA 4: Raporty Excel
    with tabs[3]:
        st.header("Generowanie raportów miesięcznych")
        df_report = st.session_state['rcp_data'].copy()
        
        if not df_report.empty:
            df_report['Data'] = pd.to_datetime(df_report['Data'])
            df_report['Miesiąc'] = df_report['Data'].dt.to_period('M').astype(str)
            
            report_month = st.selectbox("Wybierz miesiąc do eksportu", sorted(df_report['Miesiąc'].unique(), reverse=True))
            
            final_excel_df = df_report[df_report['Miesiąc'] == report_month].drop(columns=['Miesiąc'])
            final_excel_df['Data'] = final_excel_df['Data'].dt.date
            
            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                final_excel_df.to_excel(writer, index=False, sheet_name=f'Raport_{report_month}')
            
            st.download_button(
                label="Pobierz plik Excel",
                data=buffer.getvalue(),
                file_name=f"Ewidencja_Czasu_Pracy_{report_month}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary"
            )
        else:
            st.info("Brak danych do wyeksportowania.")

    # ZAKŁADKA 5: Pracownicy
    with tabs[4]:
        st.header("Zarządzanie personelem")
        col_add, col_del = st.columns(2)
        
        with col_add:
            new_emp = st.text_input("Imię i nazwisko nowego pracownika")
            if st.button("Dodaj pracownika", use_container_width=True):
                if new_emp and new_emp not in st.session_state['employees']:
                    st.session_state['employees'].append(new_emp)
                    st.success("Pracownik został dodany do systemu.")
                    st.rerun()
                    
        with col_del:
            if st.session_state['employees']:
                del_emp = st.selectbox("Wybierz pracownika do usunięcia", st.session_state['employees'])
                if st.button("Usuń pracownika", use_container_width=True):
                    st.session_state['employees'].remove(del_emp)
                    st.success("Pracownik został usunięty.")
                    st.rerun()

    # ZAKŁADKA 6: Stanowiska
    with tabs[5]:
        st.header("Zarządzanie stanowiskami")
        col_add, col_del = st.columns(2)
        
        with col_add:
            new_pos = st.text_input("Nazwa nowego stanowiska")
            if st.button("Dodaj stanowisko", use_container_width=True):
                if new_pos and new_pos not in st.session_state['positions']:
                    st.session_state['positions'].append(new_pos)
                    st.success("Stanowisko zostało dodane.")
                    st.rerun()
                    
        with col_del:
            if st.session_state['positions']:
                del_pos = st.selectbox("Wybierz stanowisko do usunięcia", st.session_state['positions'])
                if st.button("Usuń stanowisko", use_container_width=True):
                    st.session_state['positions'].remove(del_pos)
                    st.success("Stanowisko zostało usunięte.")
                    st.rerun()

    # ZAKŁADKA 7: Projekty
    with tabs[6]:
        st.header("Zarządzanie projektami")
        col_add, col_del = st.columns(2)
        
        with col_add:
            new_proj = st.text_input("Nazwa nowego projektu")
            if st.button("Dodaj projekt", use_container_width=True):
                if new_proj and new_proj not in st.session_state['projects']:
                    st.session_state['projects'].append(new_proj)
                    st.success("Projekt został dodany.")
                    st.rerun()
                    
        with col_del:
            if st.session_state['projects']:
                del_proj = st.selectbox("Wybierz projekt do usunięcia", st.session_state['projects'])
                if st.button("Usuń projekt", use_container_width=True):
                    st.session_state['projects'].remove(del_proj)
                    st.success("Projekt został usunięty.")
                    st.rerun()

    # ZAKŁADKA 8: Administratorzy
    with tabs[7]:
        st.header("Zarządzanie dostępem systemowym")
        
        if st.session_state['user_role'] != "Administrator":
            st.warning("Tylko użytkownicy z rolą Administrator mają dostęp do zarządzania kontami.")
        else:
            col_add, col_del = st.columns(2)
            
            with col_add:
                st.subheader("Dodaj nowego użytkownika")
                new_username = st.text_input("Nazwa użytkownika (Login)")
                new_password = st.text_input("Hasło", type="password")
                new_role = st.selectbox("Wybierz rolę", ["Administrator", "Kierownik"])
                
                if st.button("Utwórz konto", use_container_width=True):
                    if new_username and new_password:
                        if new_username not in st.session_state['users']:
                            st.session_state['users'][new_username] = {"password": new_password, "role": new_role}
                            st.success("Konto zostało pomyślnie utworzone.")
                            st.rerun()
                        else:
                            st.error("Użytkownik o takiej nazwie już istnieje.")
                            
            with col_del:
                st.subheader("Usuń użytkownika")
                existing_users = list(st.session_state['users'].keys())
                
                # Zabezpieczenie przed usunięciem konta, na którym jesteśmy obecnie zalogowani
                if st.session_state['current_user'] in existing_users:
                    existing_users.remove(st.session_state['current_user'])
                    
                if existing_users:
                    del_user = st.selectbox("Wybierz konto do usunięcia", existing_users)
                    if st.button("Usuń konto", use_container_width=True):
                        del st.session_state['users'][del_user]
                        st.success("Konto zostało pomyślnie usunięte.")
                        st.rerun()
                else:
                    st.info("Brak innych użytkowników do usunięcia.")

# --- KONTROLA STARTU ---
if not st.session_state['logged_in']:
    login()
else:
    main_app()