import os
import ast
import threading
import tkinter as tk
from tkinter import filedialog

MAX_SIZE_BYTES = 100 * 1024 * 1024  # 100 МБ
SUPPORTED_EXTS = {
    ".py": "Python",
    ".lua": "Lua",
    ".java": "Java",
    ".cpp": "C++",
    ".cs": "C#",
    ".rs": "Rust"
}


def check_brackets(code: str):
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = []
    errors = []
    in_string = None
    escape = False

    for line_num, line in enumerate(code.splitlines(), 1):
        for col, char in enumerate(line, 1):
            if escape:
                escape = False
                continue
            if char == '\\':
                escape = True
                continue
            if in_string:
                if char == in_string:
                    in_string = None
                continue
            if char in ('"', "'"):
                in_string = char
                continue

            if char in "([{":
                stack.append((char, line_num, col))
            elif char in ")]}":
                if not stack or stack[-1][0] != pairs[char]:
                    errors.append(f"Строка {line_num}, поз. {col}: лишняя закрывающая '{char}'")
                else:
                    stack.pop()

    for char, line_num, col in stack:
        errors.append(f"Строка {line_num}, поз. {col}: не закрыта скобка '{char}'")
    return errors


def auto_fix_code(code: str, ext: str):
    # Нормализация переносов строк, удаление trailing-пробелов и замена табов на 4 пробела
    lines = [line.rstrip().replace("\t", "    ") for line in code.splitlines()]
    fixed = "\n".join(lines) + "\n"

    # Автоматическое добавление недостающих закрывающих скобок в конец файла (если не хватает)
    pairs_open = {'(': ')', '[': ']', '{': '}'}
    stack = []
    in_string = None
    escape = False

    for char in fixed:
        if escape:
            escape = False
            continue
        if char == '\\':
            escape = True
            continue
        if in_string:
            if char == in_string:
                in_string = None
            continue
        if char in ('"', "'"):
            in_string = char
            continue
        if char in pairs_open:
            stack.append(char)
        elif char in pairs_open.values():
            if stack and pairs_open[stack[-1]] == char:
                stack.pop()

    if stack:
        closing = "".join(pairs_open[ch] for ch in reversed(stack))
        fixed += f"\n{closing}\n"

    return fixed


def analyze_and_fix(filepath: str):
    size = os.path.getsize(filepath)
    if size > MAX_SIZE_BYTES:
        return None, ["Ошибка: файл больше 100 МБ!"]

    ext = os.path.splitext(filepath)[1].lower()
    if ext not in SUPPORTED_EXTS:
        return None, [f"Неподдерживаемый формат: {ext}"]

    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        code = f.read()

    report = [f"Язык: {SUPPORTED_EXTS[ext]} | Размер: {size / 1024:.1f} КБ"]

    bracket_errors = check_brackets(code)
    report.extend(bracket_errors)

    fixed_code = auto_fix_code(code, ext)

    if ext == ".py":
        try:
            ast.parse(fixed_code)
            report.append("Python AST: критических синтаксических ошибок не найдено.")
        except SyntaxError as e:
            report.append(f"Python SyntaxError (строка {e.lineno}): {e.msg}")

    if len(report) == 1:
        report.append("Ошибок не обнаружено! Код очищен и отформатирован.")
    else:
        report.append("Выполнено базовое автоисправление (форматирование и баланс скобок).")

    return fixed_code, report


class CodeDoctorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Neformalni CodeDoctor v1.0")
        self.root.geometry("620x460")
        self.root.configure(bg="#1e1e2e")

        self.label = tk.Label(
            root,
            text="Выбери файл кода (до 100 МБ)\nPython | Lua | Java | C++ | C# | Rust",
            fg="#cdd6f4",
            bg="#1e1e2e",
            font=("Segoe UI", 12, "bold")
        )
        self.label.pack(pady=15)

        self.btn = tk.Button(
            root,
            text="Загрузить и исправить файл",
            command=self.select_file,
            bg="#89b4fa",
            fg="#11111b",
            font=("Segoe UI", 11, "bold"),
            padx=15,
            pady=8
        )
        self.btn.pack(pady=5)

        self.log = tk.Text(root, bg="#181825", fg="#a6e3a1", font=("Consolas", 10), height=16)
        self.log.pack(fill="both", expand=True, padx=15, pady=15)

    def select_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Supported Code", "*.py *.lua *.java *.cpp *.cs *.rs")]
        )
        if not path:
            return
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END, "Анализирую файл...\n")
        threading.Thread(target=self.process, args=(path,), daemon=True).start()

    def process(self, path):
        fixed_code, report = analyze_and_fix(path)
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END, "\n".join(report))

        if fixed_code:
            base, ext = os.path.splitext(path)
            out_path = f"{base}_fixed{ext}"
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(fixed_code)
            self.log.insert(tk.END, f"\n\nСохранено в: {out_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = CodeDoctorApp(root)
    root.mainloop()
