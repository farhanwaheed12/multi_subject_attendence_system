# multi_subject_attendance.py
# Advanced Student Attendance Management System
# Features: Multi-subject, students per subject, attendance tracking
# Built with Tkinter + SQLite

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

# -------------------- DATABASE CLASS --------------------
class AttendanceDB:
    def __init__(self, db_name="attendance.db"):
        self.conn = sqlite3.connect(db_name)
        self.create_tables()
        self.load_default_subjects()

    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS subjects (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT UNIQUE NOT NULL
                          )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS students (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL,
                            roll_no TEXT UNIQUE NOT NULL
                          )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS subject_students (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            subject_id INTEGER,
                            student_id INTEGER,
                            FOREIGN KEY(subject_id) REFERENCES subjects(id),
                            FOREIGN KEY(student_id) REFERENCES students(id)
                          )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS attendance (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            subject_id INTEGER,
                            student_id INTEGER,
                            date TEXT,
                            status TEXT,
                            FOREIGN KEY(subject_id) REFERENCES subjects(id),
                            FOREIGN KEY(student_id) REFERENCES students(id)
                          )''')
        self.conn.commit()

    def load_default_subjects(self):
        # Preload 7 subjects if not exists
        default_subjects = ["Math", "Physics", "Chemistry", "Biology", "CS", "English", "Economics"]
        cursor = self.conn.cursor()
        for sub in default_subjects:
            cursor.execute("INSERT OR IGNORE INTO subjects (name) VALUES (?)", (sub,))
        self.conn.commit()

    # Subject Methods
    def add_subject(self, name):
        try:
            cursor = self.conn.cursor()
            cursor.execute("INSERT INTO subjects (name) VALUES (?)", (name,))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_subjects(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name FROM subjects")
        return cursor.fetchall()

    def delete_subject(self, subject_id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM subjects WHERE id=?", (subject_id,))
        cursor.execute("DELETE FROM subject_students WHERE subject_id=?", (subject_id,))
        cursor.execute("DELETE FROM attendance WHERE subject_id=?", (subject_id,))
        self.conn.commit()

    # Student Methods
    def add_student(self, name, roll_no):
        try:
            cursor = self.conn.cursor()
            cursor.execute("INSERT INTO students (name, roll_no) VALUES (?, ?)", (name, roll_no))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    def get_students(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name, roll_no FROM students")
        return cursor.fetchall()

    def assign_student_to_subject(self, student_id, subject_id):
        cursor = self.conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO subject_students (subject_id, student_id) VALUES (?, ?)",
                       (subject_id, student_id))
        self.conn.commit()

    def get_students_by_subject(self, subject_id):
        cursor = self.conn.cursor()
        cursor.execute('''SELECT s.id, s.name, s.roll_no FROM students s
                          JOIN subject_students ss ON s.id = ss.student_id
                          WHERE ss.subject_id = ?''', (subject_id,))
        return cursor.fetchall()

    # Attendance Methods
    def mark_attendance(self, student_id, subject_id, date, status):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO attendance (subject_id, student_id, date, status) VALUES (?, ?, ?, ?)",
                       (subject_id, student_id, date, status))
        self.conn.commit()

    def get_attendance_by_subject(self, subject_id):
        cursor = self.conn.cursor()
        cursor.execute('''SELECT st.name, st.roll_no, a.date, a.status
                          FROM attendance a
                          JOIN students st ON a.student_id = st.id
                          WHERE a.subject_id = ?
                          ORDER BY a.date DESC''', (subject_id,))
        return cursor.fetchall()

# -------------------- MAIN APPLICATION CLASS --------------------
class AttendanceApp:
    def __init__(self, root):
        self.db = AttendanceDB()
        self.root = root
        self.root.title("Multi-Subject Attendance System")
        self.root.geometry("900x600")

        self.tab_control = ttk.Notebook(root)
        self.tab_subjects = ttk.Frame(self.tab_control)
        self.tab_students = ttk.Frame(self.tab_control)
        self.tab_attendance = ttk.Frame(self.tab_control)
        self.tab_view = ttk.Frame(self.tab_control)

        self.tab_control.add(self.tab_subjects, text="Subjects")
        self.tab_control.add(self.tab_students, text="Students")
        self.tab_control.add(self.tab_attendance, text="Attendance")
        self.tab_control.add(self.tab_view, text="View Attendance")
        self.tab_control.pack(expand=1, fill="both")

        self.create_subject_tab()
        self.create_student_tab()
        self.create_attendance_tab()
        self.create_view_tab()

    # ------------------ Subject Tab ------------------
    def create_subject_tab(self):
        frame = tk.Frame(self.tab_subjects)
        frame.pack(pady=10)

        tk.Label(frame, text="Subject Name:").grid(row=0, column=0, padx=5)
        self.entry_subject = tk.Entry(frame, width=30)
        self.entry_subject.grid(row=0, column=1, padx=5)
        tk.Button(frame, text="Add Subject", command=self.add_subject, bg="#4CAF50", fg="white").grid(row=0, column=2, padx=5)
        tk.Button(frame, text="Delete Subject", command=self.delete_subject, bg="#F44336", fg="white").grid(row=0, column=3, padx=5)

        self.tree_subjects = ttk.Treeview(self.tab_subjects, columns=("ID","Name"), show='headings')
        self.tree_subjects.heading("ID", text="ID")
        self.tree_subjects.heading("Name", text="Subject Name")
        self.tree_subjects.pack(fill="both", expand=True, pady=10)
        self.refresh_subject_list()

    def add_subject(self):
        name = self.entry_subject.get().strip()
        if not name:
            messagebox.showwarning("Warning", "Enter subject name")
            return
        if self.db.add_subject(name):
            messagebox.showinfo("Success", f"{name} added!")
            self.refresh_subject_list()
        else:
            messagebox.showerror("Error", "Subject already exists")
        self.entry_subject.delete(0, tk.END)

    def delete_subject(self):
        selected = self.tree_subjects.focus()
        if not selected:
            messagebox.showwarning("Warning", "Select subject")
            return
        values = self.tree_subjects.item(selected, 'values')
        self.db.delete_subject(values[0])
        self.refresh_subject_list()
        self.refresh_student_list()
        self.refresh_attendance_students()

    def refresh_subject_list(self):
        for row in self.tree_subjects.get_children():
            self.tree_subjects.delete(row)
        for sub in self.db.get_subjects():
            self.tree_subjects.insert("", tk.END, values=sub)

    # ------------------ Student Tab ------------------
    def create_student_tab(self):
        frame = tk.Frame(self.tab_students)
        frame.pack(pady=10)

        tk.Label(frame, text="Name:").grid(row=0, column=0, padx=5)
        self.entry_student_name = tk.Entry(frame, width=20)
        self.entry_student_name.grid(row=0, column=1, padx=5)

        tk.Label(frame, text="Roll No:").grid(row=0, column=2, padx=5)
        self.entry_student_roll = tk.Entry(frame, width=20)
        self.entry_student_roll.grid(row=0, column=3, padx=5)

        tk.Label(frame, text="Assign Subject:").grid(row=0, column=4, padx=5)
        self.combo_subject_student = ttk.Combobox(frame, state="readonly")
        self.combo_subject_student.grid(row=0, column=5, padx=5)

        tk.Button(frame, text="Add Student", command=self.add_student, bg="#4CAF50", fg="white").grid(row=0, column=6, padx=5)

        self.tree_students = ttk.Treeview(self.tab_students, columns=("ID","Name","Roll No","Subject"), show='headings')
        for col in ("ID","Name","Roll No","Subject"):
            self.tree_students.heading(col, text=col)
        self.tree_students.pack(fill="both", expand=True, pady=10)

        self.refresh_subject_combobox()
        self.refresh_student_list()

    def add_student(self):
        name = self.entry_student_name.get().strip()
        roll = self.entry_student_roll.get().strip()
        subject = self.combo_subject_student.get()
        if not name or not roll or not subject:
            messagebox.showwarning("Warning", "Fill all fields")
            return
        student_id = self.db.add_student(name, roll)
        if student_id is None:
            messagebox.showerror("Error", "Roll No already exists")
            return
        subject_id = [s[0] for s in self.db.get_subjects() if s[1]==subject][0]
        self.db.assign_student_to_subject(student_id, subject_id)
        messagebox.showinfo("Success", f"{name} added to {subject}")
        self.refresh_student_list()
        self.entry_student_name.delete(0, tk.END)
        self.entry_student_roll.delete(0, tk.END)

    def refresh_subject_combobox(self):
        subjects = [s[1] for s in self.db.get_subjects()]
        self.combo_subject_student['values'] = subjects

    def refresh_student_list(self):
        for row in self.tree_students.get_children():
            self.tree_students.delete(row)
        for subject in self.db.get_subjects():
            for s in self.db.get_students_by_subject(subject[0]):
                self.tree_students.insert("", tk.END, values=(s[0], s[1], s[2], subject[1]))

    # ------------------ Attendance Tab ------------------
    def create_attendance_tab(self):
        tk.Label(self.tab_attendance, text="Select Subject:").pack(pady=5)
        self.combo_attendance_subject = ttk.Combobox(self.tab_attendance, state="readonly")
        self.combo_attendance_subject.pack(pady=5)
        self.combo_attendance_subject.bind("<<ComboboxSelected>>", lambda e: self.refresh_attendance_students())

        self.tree_attendance = ttk.Treeview(self.tab_attendance, columns=("ID","Name","Roll No"), show='headings')
        for col in ("ID","Name","Roll No"):
            self.tree_attendance.heading(col, text=col)
        self.tree_attendance.pack(fill="both", expand=True, pady=10)

        btn_frame = tk.Frame(self.tab_attendance)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="Mark Present", bg="#2196F3", fg="white", command=lambda: self.mark_attendance("Present")).grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="Mark Absent", bg="#F44336", fg="white", command=lambda: self.mark_attendance("Absent")).grid(row=0, column=1, padx=5)

        self.refresh_attendance_subjects()

    def refresh_attendance_subjects(self):
        subjects = [s[1] for s in self.db.get_subjects()]
        self.combo_attendance_subject['values'] = subjects
        if subjects:
            self.combo_attendance_subject.current(0)
            self.refresh_attendance_students()

    def refresh_attendance_students(self):
        for row in self.tree_attendance.get_children():
            self.tree_attendance.delete(row)
        subject_name = self.combo_attendance_subject.get()
        if not subject_name:
            return
        subject_id = [s[0] for s in self.db.get_subjects() if s[1]==subject_name][0]
        for s in self.db.get_students_by_subject(subject_id):
            self.tree_attendance.insert("", tk.END, values=(s[0], s[1], s[2]))

    def mark_attendance(self, status):
        selected = self.tree_attendance.focus()
        if not selected:
            messagebox.showwarning("Warning", "Select student")
            return
        values = self.tree_attendance.item(selected, 'values')
        student_id = values[0]
        subject_name = self.combo_attendance_subject.get()
        subject_id = [s[0] for s in self.db.get_subjects() if s[1]==subject_name][0]
        date = datetime.now().strftime("%Y-%m-%d")
        self.db.mark_attendance(student_id, subject_id, date, status)
        messagebox.showinfo("Success", f"{values[1]} marked as {status}")

    # ------------------ View Attendance Tab ------------------
    def create_view_tab(self):
        tk.Label(self.tab_view, text="Select Subject:").pack(pady=5)
        self.combo_view_subject = ttk.Combobox(self.tab_view, state="readonly")
        self.combo_view_subject.pack(pady=5)
        self.combo_view_subject.bind("<<ComboboxSelected>>", lambda e: self.refresh_view_attendance())

        self.tree_view = ttk.Treeview(self.tab_view, columns=("Name","Roll No","Date","Status"), show='headings')
        for col in ("Name","Roll No","Date","Status"):
            self.tree_view.heading(col, text=col)
        self.tree_view.pack(fill="both", expand=True, pady=10)

        tk.Button(self.tab_view, text="Refresh", command=self.refresh_view_attendance, bg="#9C27B0", fg="white").pack(pady=5)
        self.refresh_view_subjects()

    def refresh_view_subjects(self):
        subjects = [s[1] for s in self.db.get_subjects()]
        self.combo_view_subject['values'] = subjects
        if subjects:
            self.combo_view_subject.current(0)
            self.refresh_view_attendance()

    def refresh_view_attendance(self):
        for row in self.tree_view.get_children():
            self.tree_view.delete(row)
        subject_name = self.combo_view_subject.get()
        if not subject_name:
            return
        subject_id = [s[0] for s in self.db.get_subjects() if s[1]==subject_name][0]
        for record in self.db.get_attendance_by_subject(subject_id):
            self.tree_view.insert("", tk.END, values=record)

# -------------------- RUN PROGRAM --------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = AttendanceApp(root)
    root.mainloop()