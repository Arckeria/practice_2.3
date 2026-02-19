import tkinter as tk
from tkinter import messagebox, ttk, scrolledtext
import urllib.request
import urllib.error
import json
import threading
import webbrowser
import time
import os
import platform



class SiteCheckerApp:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)

        self.urls = [
            "https://github.com/",
            "https://www.binance.com/en",
            "https://tomtit.tomsk.ru/",
            "https://jsonplaceholder.typicode.com/",
            "https://moodle.tomtit-tomsk.ru/"
        ]

        self.create_widgets()

    def create_widgets(self):
        title_label = ttk.Label(self.frame, text="Проверка доступности сайтов", font=("Arial", 14, "bold"))
        title_label.pack(pady=10)

        columns = ("URL", "Доступность", "Код ответа")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings", height=10)

        self.tree.heading("URL", text="URL")
        self.tree.heading("Доступность", text="Доступность")
        self.tree.heading("Код ответа", text="Код ответа")

        self.tree.column("URL", width=300)
        self.tree.column("Доступность", width=150)
        self.tree.column("Код ответа", width=100)

        scrollbar = ttk.Scrollbar(self.frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        btn_frame = ttk.Frame(self.frame)
        btn_frame.pack(fill=tk.X, pady=10)

        ttk.Button(btn_frame, text="Проверить все", command=self.check_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Добавить URL", command=self.add_url_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Удалить выбранный", command=self.delete_selected).pack(side=tk.LEFT, padx=5)

        self.status_var = tk.StringVar()
        self.status_var.set("Готов к проверке")
        status_label = ttk.Label(self.frame, textvariable=self.status_var)
        status_label.pack(pady=5)

    def check_all(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.status_var.set("Проверка...")

        def check():
            results = []
            for url in self.urls:
                result = self.check_url(url)
                results.append((url, result[0], result[1]))
                self.parent.after(0, lambda u=url, a=result[0], c=result[1]:
                self.tree.insert("", tk.END, values=(u, a, c)))
                time.sleep(0.5)

            self.parent.after(0, lambda: self.status_var.set("Проверка завершена"))

        thread = threading.Thread(target=check)
        thread.daemon = True
        thread.start()

    def check_url(self, url):
        try:
            req = urllib.request.Request(
                url,
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            response = urllib.request.urlopen(req, timeout=5)
            status_code = response.getcode()

            if 200 <= status_code < 300:
                availability = "доступен"
            elif status_code == 401 or status_code == 403:
                availability = "вход запрещен"
            elif status_code == 404:
                availability = "не найден"
            elif 500 <= status_code < 600:
                availability = "ошибка сервера"
            else:
                availability = "не доступен"

            return availability, status_code

        except urllib.error.HTTPError as e:
            if e.code == 401 or e.code == 403:
                return "вход запрещен", e.code
            elif e.code == 404:
                return "не найден", e.code
            else:
                return "ошибка", e.code
        except urllib.error.URLError:
            return "не доступен", "N/A"
        except:
            return "ошибка", "N/A"

    def add_url_dialog(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title("Добавить URL")
        dialog.geometry("400x150")

        ttk.Label(dialog, text="Введите URL:").pack(pady=10)
        entry = ttk.Entry(dialog, width=50)
        entry.pack(pady=5)

        def add():
            url = entry.get().strip()
            if url:
                self.urls.append(url)
                dialog.destroy()
                messagebox.showinfo("Успех", "URL добавлен")
            else:
                messagebox.showerror("Ошибка", "Введите URL")

        ttk.Button(dialog, text="Добавить", command=add).pack(pady=10)

    def delete_selected(self):
        selection = self.tree.selection()
        if selection:
            item = self.tree.item(selection[0])
            url = item['values'][0]
            if url in self.urls:
                self.urls.remove(url)
                self.tree.delete(selection[0])
                messagebox.showinfo("Успех", "URL удален")

    def get_frame(self):
        return self.frame



class SystemMonitorApp:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)
        self.running = True
        self.create_widgets()
        self.update_monitor()

    def create_widgets(self):
        title_label = ttk.Label(self.frame, text="Системный монитор", font=("Arial", 14, "bold"))
        title_label.pack(pady=10)

        try:
            import psutil
            self.has_psutil = True
        except ImportError:
            self.has_psutil = False
            warning_label = ttk.Label(self.frame,
                                      text="ВНИМАНИЕ: Для полной функциональности установите psutil\n"
                                           "pip install psutil\n"
                                           "Сейчас будет показана только информация о диске",
                                      foreground="red")
            warning_label.pack(pady=10)

        cpu_frame = ttk.LabelFrame(self.frame, text="Процессор (CPU)", padding=10)
        cpu_frame.pack(fill=tk.X, padx=10, pady=5)

        self.cpu_label = ttk.Label(cpu_frame, text="Загрузка: -- %")
        self.cpu_label.pack(anchor=tk.W)

        self.cpu_progress = ttk.Progressbar(cpu_frame, length=300, mode='determinate')
        self.cpu_progress.pack(fill=tk.X, pady=5)

        ram_frame = ttk.LabelFrame(self.frame, text="Оперативная память (RAM)", padding=10)
        ram_frame.pack(fill=tk.X, padx=10, pady=5)

        self.ram_label = ttk.Label(ram_frame, text="Использовано: -- %")
        self.ram_label.pack(anchor=tk.W)

        self.ram_progress = ttk.Progressbar(ram_frame, length=300, mode='determinate')
        self.ram_progress.pack(fill=tk.X, pady=5)

        self.ram_details = ttk.Label(ram_frame, text="-- GB из -- GB")
        self.ram_details.pack(anchor=tk.W)

        disk_frame = ttk.LabelFrame(self.frame, text="Дисковое пространство", padding=10)
        disk_frame.pack(fill=tk.X, padx=10, pady=5)

        self.disk_label = ttk.Label(disk_frame, text="Загруженность диска: -- %")
        self.disk_label.pack(anchor=tk.W)

        self.disk_progress = ttk.Progressbar(disk_frame, length=300, mode='determinate')
        self.disk_progress.pack(fill=tk.X, pady=5)

        self.disk_details = ttk.Label(disk_frame, text="-- GB из -- GB")
        self.disk_details.pack(anchor=tk.W)

        ttk.Button(self.frame, text="Обновить сейчас", command=self.update_now).pack(pady=10)

    def update_monitor(self):
        if not self.running:
            return

        self.update_stats()
        self.parent.after(2000, self.update_monitor)

    def update_now(self):
        self.update_stats()

    def update_stats(self):
        if self.has_psutil:
            import psutil

            # CPU
            cpu_percent = psutil.cpu_percent()
            self.cpu_label.config(text=f"Загрузка: {cpu_percent}%")
            self.cpu_progress['value'] = cpu_percent

            ram = psutil.virtual_memory()
            ram_percent = ram.percent
            ram_used_gb = ram.used / (1024 ** 3)
            ram_total_gb = ram.total / (1024 ** 3)

            self.ram_label.config(text=f"Использовано: {ram_percent}%")
            self.ram_progress['value'] = ram_percent
            self.ram_details.config(text=f"{ram_used_gb:.1f} GB из {ram_total_gb:.1f} GB")

            if platform.system() == "Windows":
                disk = psutil.disk_usage("C:\\")
            else:
                disk = psutil.disk_usage("/")

            disk_percent = disk.percent
            disk_used_gb = disk.used / (1024 ** 3)
            disk_total_gb = disk.total / (1024 ** 3)

            self.disk_label.config(text=f"Загруженность диска: {disk_percent}%")
            self.disk_progress['value'] = disk_percent
            self.disk_details.config(text=f"{disk_used_gb:.1f} GB из {disk_total_gb:.1f} GB")
        else:
            try:
                if platform.system() == "Windows":
                    import shutil
                    disk = shutil.disk_usage("C:\\")
                else:
                    import shutil
                    disk = shutil.disk_usage("/")

                disk_percent = (disk.used / disk.total) * 100
                disk_used_gb = disk.used / (1024 ** 3)
                disk_total_gb = disk.total / (1024 ** 3)

                self.disk_label.config(text=f"Загрузка: {disk_percent:.1f}%")
                self.disk_progress['value'] = disk_percent
                self.disk_details.config(text=f"{disk_used_gb:.1f} GB из {disk_total_gb:.1f} GB")
            except:
                pass

    def stop(self):
        self.running = False

    def get_frame(self):
        return self.frame



class CurrencyMonitorApp:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)

        self.URL = "https://www.cbr-xml-daily.ru/daily_json.js"
        self.SAVE_FILE = "save.json"

        self.groups = self.load_groups()
        self.current_data = None

        self.create_widgets()
        self.load_currency_data()

    def load_groups(self):
        try:
            with open(self.SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}

    def save_groups(self):
        with open(self.SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(self.groups, f, ensure_ascii=False, indent=2)

    def create_widgets(self):
        self.notebook = ttk.Notebook(self.frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.all_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.all_frame, text="Все валюты")
        self.create_all_currencies_tab()

        self.search_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.search_frame, text="Поиск валюты")
        self.create_search_tab()

        self.groups_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.groups_frame, text="Мои группы")
        self.create_groups_tab()

    def create_all_currencies_tab(self):
        columns = ("Код", "Название", "Курс", "Номинал")
        self.tree = ttk.Treeview(self.all_frame, columns=columns, show="headings", height=15)

        self.tree.heading("Код", text="Код")
        self.tree.heading("Название", text="Название")
        self.tree.heading("Курс", text="Курс (руб.)")
        self.tree.heading("Номинал", text="Номинал")

        self.tree.column("Код", width=80)
        self.tree.column("Название", width=250)
        self.tree.column("Курс", width=100)
        self.tree.column("Номинал", width=80)

        scrollbar = ttk.Scrollbar(self.all_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Button(self.all_frame, text="Обновить курсы", command=self.load_currency_data).pack(pady=5)

    def create_search_tab(self):
        search_frame = ttk.Frame(self.search_frame)
        search_frame.pack(fill=tk.X, pady=10)

        ttk.Label(search_frame, text="Код валюты:").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(search_frame, width=10)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Найти", command=self.search_currency).pack(side=tk.LEFT, padx=5)

        self.search_result = tk.Text(self.search_frame, height=15, width=60)
        self.search_result.pack(pady=10, fill=tk.BOTH, expand=True)

    def create_groups_tab(self):
        left_frame = ttk.Frame(self.groups_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        ttk.Label(left_frame, text="Мои группы:").pack(anchor=tk.W)

        self.groups_listbox = tk.Listbox(left_frame, height=15)
        self.groups_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        self.groups_listbox.bind('<<ListboxSelect>>', self.on_group_select)

        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="Создать группу", command=self.create_group_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Удалить группу", command=self.delete_group).pack(side=tk.LEFT, padx=2)

        right_frame = ttk.Frame(self.groups_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)

        ttk.Label(right_frame, text="Валюты в группе:").pack(anchor=tk.W)

        self.currencies_listbox = tk.Listbox(right_frame, height=15)
        self.currencies_listbox.pack(fill=tk.BOTH, expand=True, pady=5)

        curr_btn_frame = ttk.Frame(right_frame)
        curr_btn_frame.pack(fill=tk.X)

        ttk.Button(curr_btn_frame, text="Добавить валюту", command=self.add_currency_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(curr_btn_frame, text="Удалить валюту", command=self.remove_currency).pack(side=tk.LEFT, padx=2)

        self.update_groups_list()

    def load_currency_data(self):
        def load():
            try:
                req = urllib.request.Request(
                    self.URL,
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                response = urllib.request.urlopen(req, timeout=10)
                data_json = response.read().decode('utf-8')
                self.current_data = json.loads(data_json)

                self.parent.after(0, self.update_currencies_table)
            except:
                self.parent.after(0, lambda: messagebox.showerror("Ошибка", "Не удалось загрузить данные"))

        thread = threading.Thread(target=load)
        thread.daemon = True
        thread.start()

    def update_currencies_table(self):
        if not self.current_data:
            return

        for item in self.tree.get_children():
            self.tree.delete(item)

        currencies = self.current_data["Valute"]
        for code, currency in currencies.items():
            self.tree.insert("", tk.END, values=(
                code,
                currency["Name"],
                currency["Value"],
                currency["Nominal"]
            ))

    def search_currency(self):
        code = self.search_entry.get().upper()

        if not code:
            messagebox.showwarning("Предупреждение", "Введите код валюты")
            return

        if not self.current_data:
            messagebox.showwarning("Предупреждение", "Данные не загружены")
            return

        self.search_result.delete(1.0, tk.END)

        if code in self.current_data["Valute"]:
            currency = self.current_data["Valute"][code]
            result = f"Код: {code}\n"
            result += f"Название: {currency['Name']}\n"
            result += f"Курс: {currency['Value']} руб.\n"
            result += f"Номинал: {currency['Nominal']}\n"
            result += f"Предыдущий курс: {currency['Previous']} руб.\n"
            result += f"Изменение: {currency['Value'] - currency['Previous']:+.4f}"
            self.search_result.insert(1.0, result)
        else:
            self.search_result.insert(1.0, f"Валюта {code} не найдена")

    def update_groups_list(self):
        self.groups_listbox.delete(0, tk.END)
        for group_name in self.groups.keys():
            self.groups_listbox.insert(tk.END, group_name)

    def on_group_select(self, event):
        selection = self.groups_listbox.curselection()
        if selection:
            group_name = self.groups_listbox.get(selection[0])
            self.show_group_currencies(group_name)

    def show_group_currencies(self, group_name):
        self.currencies_listbox.delete(0, tk.END)

        if group_name in self.groups:
            for code in self.groups[group_name]:
                display_text = code
                if self.current_data and code in self.current_data["Valute"]:
                    currency = self.current_data["Valute"][code]
                    display_text += f" - {currency['Name']}: {currency['Value']} руб."
                self.currencies_listbox.insert(tk.END, display_text)

    def create_group_dialog(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title("Создать группу")
        dialog.geometry("300x150")

        ttk.Label(dialog, text="Название группы:").pack(pady=10)
        entry = ttk.Entry(dialog, width=30)
        entry.pack(pady=5)

        def create():
            name = entry.get().strip()
            if name:
                if name not in self.groups:
                    self.groups[name] = []
                    self.save_groups()
                    self.update_groups_list()
                    dialog.destroy()
                    messagebox.showinfo("Успех", f"Группа '{name}' создана")
                else:
                    messagebox.showerror("Ошибка", "Группа уже существует")
            else:
                messagebox.showerror("Ошибка", "Введите название группы")

        ttk.Button(dialog, text="Создать", command=create).pack(pady=10)

    def delete_group(self):
        selection = self.groups_listbox.curselection()
        if selection:
            group_name = self.groups_listbox.get(selection[0])
            if messagebox.askyesno("Подтверждение", f"Удалить группу '{group_name}'?"):
                del self.groups[group_name]
                self.save_groups()
                self.update_groups_list()
                self.currencies_listbox.delete(0, tk.END)

    def add_currency_dialog(self):
        selection = self.groups_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите группу")
            return

        group_name = self.groups_listbox.get(selection[0])

        dialog = tk.Toplevel(self.parent)
        dialog.title("Добавить валюту")
        dialog.geometry("300x150")

        ttk.Label(dialog, text="Код валюты:").pack(pady=10)
        entry = ttk.Entry(dialog, width=10)
        entry.pack(pady=5)

        def add():
            code = entry.get().upper()
            if code:
                if self.current_data and code in self.current_data["Valute"]:
                    if code not in self.groups[group_name]:
                        self.groups[group_name].append(code)
                        self.save_groups()
                        self.show_group_currencies(group_name)
                        dialog.destroy()
                        messagebox.showinfo("Успех", f"Валюта {code} добавлена")
                    else:
                        messagebox.showerror("Ошибка", "Валюта уже в группе")
                else:
                    messagebox.showerror("Ошибка", "Неверный код валюты")
            else:
                messagebox.showerror("Ошибка", "Введите код валюты")

        ttk.Button(dialog, text="Добавить", command=add).pack(pady=10)

    def remove_currency(self):
        group_selection = self.groups_listbox.curselection()
        curr_selection = self.currencies_listbox.curselection()

        if not group_selection or not curr_selection:
            messagebox.showwarning("Предупреждение", "Выберите группу и валюту")
            return

        group_name = self.groups_listbox.get(group_selection[0])
        currency_text = self.currencies_listbox.get(curr_selection[0])
        code = currency_text.split()[0]

        if messagebox.askyesno("Подтверждение", f"Удалить валюту {code} из группы?"):
            self.groups[group_name].remove(code)
            self.save_groups()
            self.show_group_currencies(group_name)

    def get_frame(self):
        return self.frame



class GitHubApp:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)
        self.create_widgets()

    def create_widgets(self):
        self.notebook = ttk.Notebook(self.frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.profile_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.profile_frame, text="Профиль пользователя")
        self.create_profile_tab()

        self.repos_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.repos_frame, text="Репозитории")
        self.create_repos_tab()

        self.search_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.search_frame, text="Поиск репозиториев")
        self.create_search_tab()

    def create_profile_tab(self):
        top_frame = ttk.Frame(self.profile_frame)
        top_frame.pack(fill=tk.X, pady=10)

        ttk.Label(top_frame, text="Имя пользователя:").pack(side=tk.LEFT, padx=5)
        self.profile_entry = ttk.Entry(top_frame, width=30)
        self.profile_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Получить профиль", command=self.get_profile).pack(side=tk.LEFT, padx=5)

        self.profile_text = scrolledtext.ScrolledText(self.profile_frame, height=20, font=("Courier", 10))
        self.profile_text.pack(fill=tk.BOTH, expand=True, pady=10)

    def create_repos_tab(self):
        top_frame = ttk.Frame(self.repos_frame)
        top_frame.pack(fill=tk.X, pady=10)

        ttk.Label(top_frame, text="Имя пользователя:").pack(side=tk.LEFT, padx=5)
        self.repos_entry = ttk.Entry(top_frame, width=30)
        self.repos_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Получить репозитории", command=self.get_repos).pack(side=tk.LEFT, padx=5)

        columns = ("Название", "Язык", "Звёзды", "Форки")
        self.repos_tree = ttk.Treeview(self.repos_frame, columns=columns, show="headings", height=15)

        self.repos_tree.heading("Название", text="Название")
        self.repos_tree.heading("Язык", text="Язык")
        self.repos_tree.heading("Звёзды", text="Звёзды")
        self.repos_tree.heading("Форки", text="Форки")

        self.repos_tree.column("Название", width=250)
        self.repos_tree.column("Язык", width=100)
        self.repos_tree.column("Звёзды", width=70)
        self.repos_tree.column("Форки", width=70)

        scrollbar = ttk.Scrollbar(self.repos_frame, orient=tk.VERTICAL, command=self.repos_tree.yview)
        self.repos_tree.configure(yscrollcommand=scrollbar.set)

        self.repos_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.repos_tree.bind("<Double-1>", self.open_repo_url)

    def create_search_tab(self):
        top_frame = ttk.Frame(self.search_frame)
        top_frame.pack(fill=tk.X, pady=10)

        ttk.Label(top_frame, text="Поисковый запрос:").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(top_frame, width=40)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Искать", command=self.search_repos).pack(side=tk.LEFT, padx=5)

        self.search_result = scrolledtext.ScrolledText(self.search_frame, height=20, font=("Courier", 10))
        self.search_result.pack(fill=tk.BOTH, expand=True, pady=10)

    def make_request(self, url):
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; GitHubApp/1.0)'}
        )
        response = urllib.request.urlopen(req, timeout=10)
        return json.loads(response.read().decode('utf-8'))

    def get_profile(self):
        username = self.profile_entry.get().strip()
        if not username:
            messagebox.showwarning("Предупреждение", "Введите имя пользователя")
            return

        self.profile_text.delete(1.0, tk.END)

        def load():
            try:
                url = f"https://api.github.com/users/{username}"
                data = self.make_request(url)

                result = f"{'=' * 60}\n"
                result += f"ПРОФИЛЬ ПОЛЬЗОВАТЕЛЯ: {username}\n"
                result += f"{'=' * 60}\n\n"

                result += f"Имя: {data.get('name', 'Не указано')}\n"
                result += f"Логин: {data.get('login', '')}\n"
                result += f"Биография: {data.get('bio', 'Не указана')}\n"
                result += f"Профиль: {data.get('html_url', '')}\n"
                result += f"Компания: {data.get('company', 'Не указана')}\n"
                result += f"Расположение: {data.get('location', 'Не указано')}\n"
                result += f"Email: {data.get('email', 'Не указан')}\n\n"

                result += f"СТАТИСТИКА:\n"
                result += f"  Репозиториев: {data.get('public_repos', 0)}\n"
                result += f"  Подписчиков: {data.get('followers', 0)}\n"
                result += f"  Подписок: {data.get('following', 0)}\n"

                self.parent.after(0, lambda: self.profile_text.insert(1.0, result))

            except urllib.error.HTTPError as e:
                if e.code == 404:
                    self.parent.after(0, lambda: messagebox.showerror("Ошибка", f"Пользователь {username} не найден"))
                else:
                    self.parent.after(0, lambda: messagebox.showerror("Ошибка", f"HTTP {e.code}: {e.reason}"))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=load)
        thread.daemon = True
        thread.start()

    def get_repos(self):
        username = self.repos_entry.get().strip()
        if not username:
            messagebox.showwarning("Предупреждение", "Введите имя пользователя")
            return

        for item in self.repos_tree.get_children():
            self.repos_tree.delete(item)

        def load():
            try:
                url = f"https://api.github.com/users/{username}/repos?per_page=100"
                repos = self.make_request(url)

                for repo in repos:
                    self.parent.after(0, lambda r=repo: self.repos_tree.insert("", tk.END, values=(
                        r['name'],
                        r.get('language', 'Не указан'),
                        r['stargazers_count'],
                        r['forks_count']
                    ), tags=(r['html_url'],)))

            except urllib.error.HTTPError as e:
                if e.code == 404:
                    self.parent.after(0, lambda: messagebox.showerror("Ошибка", f"Пользователь {username} не найден"))
                else:
                    self.parent.after(0, lambda: messagebox.showerror("Ошибка", f"HTTP {e.code}: {e.reason}"))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=load)
        thread.daemon = True
        thread.start()

    def search_repos(self):
        query = self.search_entry.get().strip()
        if not query:
            messagebox.showwarning("Предупреждение", "Введите поисковый запрос")
            return

        self.search_result.delete(1.0, tk.END)

        def search():
            try:
                url = f"https://api.github.com/search/repositories?q={urllib.parse.quote(query)}&per_page=30"
                data = self.make_request(url)

                result = f"{'=' * 60}\n"
                result += f"РЕЗУЛЬТАТЫ ПОИСКА: '{query}'\n"
                result += f"Найдено: {data['total_count']} репозиториев\n"
                result += f"{'=' * 60}\n\n"

                for i, repo in enumerate(data['items'], 1):
                    result += f"{i}. {repo['full_name']}\n"
                    result += f"   Ссылка: {repo['html_url']}\n"
                    result += f"   Описание: {repo.get('description', 'Нет описания')}\n"
                    result += f"   Язык: {repo.get('language', 'Не указан')}\n"
                    result += f"   Звёзд: {repo['stargazers_count']}\n\n"

                self.parent.after(0, lambda: self.search_result.insert(1.0, result))

            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Ошибка", str(e)))

        thread = threading.Thread(target=search)
        thread.daemon = True
        thread.start()

    def open_repo_url(self, event):
        selection = self.repos_tree.selection()
        if selection:
            tags = self.repos_tree.item(selection[0], 'tags')
            if tags and tags[0]:
                webbrowser.open(tags[0])

    def get_frame(self):
        return self.frame



class MainApplication:
    def __init__(self, root):
        self.root = root
        self.root.title("Практическая работа 2.3 - Все задания")
        self.root.geometry("1000x700")

        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Выход", command=self.root.quit)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Справка", menu=help_menu)
        help_menu.add_command(label="О программе", command=self.show_about)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.task1 = SiteCheckerApp(self.notebook)
        self.notebook.add(self.task1.get_frame(), text="Задание 1 - Проверка сайтов")

        self.task2 = SystemMonitorApp(self.notebook)
        self.notebook.add(self.task2.get_frame(), text="Задание 2 - Системный монитор")

        self.task3 = CurrencyMonitorApp(self.notebook)
        self.notebook.add(self.task3.get_frame(), text="Задание 3 - Курс валют")

        self.task4 = GitHubApp(self.notebook)
        self.notebook.add(self.task4.get_frame(), text="Задание 4 - GitHub API")

        self.status_var = tk.StringVar()
        self.status_var.set("Готов к работе. Выберите задание.")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

    def on_tab_change(self, event):
        tab_id = self.notebook.select()
        tab_text = self.notebook.tab(tab_id, "text")
        self.status_var.set(f"Текущее задание: {tab_text}")

    def show_about(self):
        about_text = "Практическая работа 2.3\n\n"
        about_text += "Выполнены все задания из практической 2.2\n"
        about_text += "с графическим интерфейсом на Tkinter\n\n"
        about_text += "Задания:\n"
        about_text += "1. Проверка доступности сайтов\n"
        about_text += "2. Системный монитор\n"
        about_text += "3. Мониторинг курса валют\n"
        about_text += "4. GitHub API клиент"
        messagebox.showinfo("О программе", about_text)


def main():
    root = tk.Tk()
    app = MainApplication(root)

    def on_closing():
        if hasattr(app.task2, 'stop'):
            app.task2.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()