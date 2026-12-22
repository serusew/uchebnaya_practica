import json
import tkinter as tk
from tkinter import ttk
from urllib.request import urlopen
from urllib.error import URLError

BASE_URL = "http://127.0.0.1:3007"
TYPES = {"assignment": "Задание", "test": "Контрольная", "exam": "Экзамен"}
STATUSES = {"open": "Открыто", "done": "Завершено"}


def refresh():
    try:
        with urlopen(BASE_URL + "/events", timeout=5) as response:
            events = json.load(response)["items"]
    except (URLError, OSError, ValueError, KeyError):
        message.config(text="Нет связи с сервером. Запустите сервер и нажмите «Обновить список».", foreground="firebrick")
        return
    for row in table.get_children():
        table.delete(row)
    for event in events:
        table.insert("", "end", values=(
            event["title"], event["subject"], TYPES.get(event["type"], event["type"]),
            event["dueAt"], STATUSES.get(event["status"], event["status"])
        ))
    message.config(text=f"Загружено событий: {len(events)}", foreground="darkgreen")


window = tk.Tk()
window.title("Дедлайны колледжа")
window.geometry("1100x480")
window.minsize(800, 350)
frame = ttk.Frame(window, padding=16)
frame.pack(fill="both", expand=True)
ttk.Label(frame, text="События колледжа", font=("Segoe UI", 18, "bold")).pack(anchor="w")
ttk.Button(frame, text="Обновить список", command=refresh).pack(anchor="w", pady=12)
columns = ("title", "subject", "type", "dueAt", "status")
table = ttk.Treeview(frame, columns=columns, show="headings", height=12)
for key, label, width in zip(columns, ("Название", "Дисциплина", "Тип", "Срок", "Статус"), (220, 210, 110, 190, 110)):
    table.heading(key, text=label)
    table.column(key, width=width, minwidth=80)
table.pack(fill="both", expand=True)
message = ttk.Label(frame, text="")
message.pack(anchor="w", pady=8)
window.after(100, refresh)
window.mainloop()
