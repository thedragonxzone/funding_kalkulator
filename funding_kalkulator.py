import sys
import gi
import os

# Wymagamy wersji GTK 3.0 (stabilna, łatwiejsza obsługa ikon w skryptach)
try:
    gi.require_version('Gtk', '3.0')
except ValueError:
    print("BŁĄD: Nie znaleziono biblioteki GTK 3. Zainstaluj: sudo apt install gir1.2-gtk-3.0")
    sys.exit(1)

from gi.repository import Gtk, Gdk, Gio

# ==========================================
# 🎨 TUTAJ MOŻESZ ZMIENIĆ WYGLĄD (CSS)
# ==========================================
CSS_STYLE = b"""
* {
    font-family: 'Ubuntu';
    font-size: 20px;
}

label {
    padding-bottom: 5px;
}

button {
    font-weight: bold;
    padding: 10px;
}
"""
# ==========================================

class FundingCalculator(Gtk.Window):
    def __init__(self, app):
        # W GTK3 ApplicationWindow podpina się nieco inaczej, ale dziedziczenie
        # po Gtk.Window i przypisanie self.application działa uniwersalnie.
        super().__init__(application=app)

        self.set_title("Funding Kalkulator")
        self.set_default_size(500, 550)
        self.set_position(Gtk.WindowPosition.CENTER) # Centrowanie okna w GTK3
        
        # --- OBSŁUGA IKONY (Działa w GTK 3) ---
        katalog_skryptu = os.path.dirname(os.path.abspath(__file__))
        # Zmień nazwę pliku, jeśli masz np. .png
        sciezka_do_ikony = os.path.join(katalog_skryptu, "funding_kalkulator_ikona.svg")
        
        if os.path.exists(sciezka_do_ikony):
            try:
                self.set_icon_from_file(sciezka_do_ikony)
                print(f"Załadowano ikonę: {sciezka_do_ikony}")
            except Exception as e:
                print(f"Błąd ładowania ikony: {e}")
        else:
            print(f"Nie znaleziono pliku ikony: {sciezka_do_ikony}")

        # Główny kontener
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        
        # Marginesy (W GTK3: left/right/top/bottom zamiast start/end)
        main_box.set_margin_top(25)
        main_box.set_margin_bottom(25)
        main_box.set_margin_left(25)
        main_box.set_margin_right(25)
        
        # W GTK3 używamy add() zamiast set_child()
        self.add(main_box)

        # Tytuł
        header_label = Gtk.Label()
        header_label.set_markup("<b>Kalkulator Bitget (Futures) Pozycja Market</b>")
        # W GTK3 używamy pack_start(widget, expand, fill, padding)
        main_box.pack_start(header_label, False, False, 0)

        # --- Pola wprowadzania ---
        
        # 1. Margin
        self.margin_input = self.create_input_row(main_box, "Margin (USDT):", "Np. 100")
        
        # 2. Dźwignia
        self.leverage_input = self.create_input_row(main_box, "Dźwignia (x):", "Np. 10")
        self.leverage_input.set_text("10")
        
        # 3. Funding Rate
        self.rate_input = self.create_input_row(main_box, "Funding Rate (%):", "Np. -0.17")
        self.rate_input.connect("activate", self.on_calculate_clicked)

        # Przycisk
        calc_button = Gtk.Button(label="OBLICZ (Enter)")
        calc_button.connect("clicked", self.on_calculate_clicked)
        # Marginesy na widżetach w GTK3
        calc_button.set_margin_top(15)
        main_box.pack_start(calc_button, False, False, 0)

        # Wynik
        self.result_label = Gtk.Label()
        self.result_label.set_markup("Wpisz dane i wciśnij Enter 🐱")
        self.result_label.set_justify(Gtk.Justification.CENTER)
        self.result_label.set_line_wrap(True) # set_line_wrap w GTK3
        self.result_label.set_margin_top(15)
        main_box.pack_start(self.result_label, False, False, 0)

    def create_input_row(self, parent, label_text, placeholder):
        row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=15)
        
        label = Gtk.Label(label=label_text)
        label.set_xalign(0) # Wyrównanie do lewej
        label.set_size_request(200, -1)
        
        entry = Gtk.Entry()
        entry.set_placeholder_text(placeholder)
        
        # Pakowanie do rzędu
        row_box.pack_start(label, False, False, 0)
        row_box.pack_start(entry, True, True, 0) # Entry rozszerza się (True, True)
        
        # Pakowanie rzędu do głównego pudełka
        parent.pack_start(row_box, False, False, 0)
        return entry

    def on_calculate_clicked(self, widget):
        try:
            # Pobieranie tekstu i zamiana przecinka na kropkę
            margin_str = self.margin_input.get_text().replace(',', '.')
            leverage_str = self.leverage_input.get_text().replace(',', '.')
            rate_str = self.rate_input.get_text().replace(',', '.')

            if not margin_str or not leverage_str or not rate_str:
                self.result_label.set_markup("<span foreground='red'>Wypełnij wszystkie pola!</span>")
                return

            margin = float(margin_str)
            leverage = float(leverage_str)
            rate_percent = float(rate_str)

            # --- LOGIKA ---
            position_value = margin * leverage
            funding_fee = position_value * (rate_percent / 100)
            funding_fee_abs = abs(funding_fee)

            # Prowizje Bitget (Taker 0.06%)
            taker_rate = 0.0006
            open_fee = position_value * taker_rate
            close_fee = position_value * taker_rate
            total_commissions = open_fee + close_fee

            # --- WYNIK ---
            info_text = f"Pozycja: <b>{position_value:,.2f} USDT</b>\n"
            info_text += f"<small>Prowizje (Open+Close): {total_commissions:.2f} USDT</small>\n\n"

            if funding_fee > 0:
                funding_msg = (f"<span foreground='red'>LONG PŁACI: {funding_fee_abs:.4f} USDT</span>\n"
                               f"<span foreground='#4CAF50'>SHORT ZARABIA: {funding_fee_abs:.4f} USDT</span>")
            else:
                funding_msg = (f"<span foreground='#4CAF50'>LONG ZARABIA: {funding_fee_abs:.4f} USDT</span>\n"
                               f"<span foreground='red'>SHORT PŁACI: {funding_fee_abs:.4f} USDT</span>")

            final_msg = info_text + "<b>FUNDING:</b>\n" + funding_msg
            self.result_label.set_markup(final_msg)

        except ValueError:
            self.result_label.set_markup("<span foreground='red'>Błąd: Wpisz liczby!</span>")

class FundingApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.example.fundingcalc",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self):
        # Ładowanie stylów CSS w GTK 3
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS_STYLE)
        
        # W GTK3 pobieramy Screen, a nie Display
        screen = Gdk.Screen.get_default()
        if screen:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

        win = FundingCalculator(self)
        win.show_all() # W GTK3 trzeba jawnie pokazać wszystkie widżety

if __name__ == "__main__":
    app = FundingApp()
    sys.exit(app.run(sys.argv))