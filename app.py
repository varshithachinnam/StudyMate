"""StudyMate - Smart Student Productivity Dashboard."""

import json
from datetime import date

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="StudyMate", page_icon="🎓", layout="wide")

GRADE_POINTS = {"O": 10, "A+": 9, "A": 8, "B+": 7, "B": 6, "C": 5, "F": 0}
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
EXPENSE_TYPES = ["Food", "Travel", "Books", "Fun", "Other"]
DATA_KEYS = ["tasks", "study", "expenses", "notes"]
QUIZ = [
    ("Which data structure follows FIFO?",
     ["Stack", "Queue", "Tree", "Graph"], "Queue"),
    ("Time complexity of binary search?",
     ["O(n)", "O(log n)", "O(n^2)", "O(1)"], "O(log n)"),
    ("Which keyword defines a function in Python?",
     ["func", "define", "def", "lambda"], "def"),
    ("Which SQL command reads data?",
     ["SELECT", "UPDATE", "DELETE", "INSERT"], "SELECT"),
    ("Which layer of the OSI model does routing?",
     ["Physical", "Transport", "Network", "Session"], "Network"),
]

st.markdown("""
<style>
.hero {padding: 24px; border-radius: 16px; margin-bottom: 18px;
       background: linear-gradient(90deg, #4f46e5, #0d9488);}
.hero h1, .hero p {color: white; margin: 0;}
div[data-testid="stMetric"] {border: 1px solid #6366f1;
       border-radius: 12px; padding: 12px;}
</style>
<div class="hero"><h1>🎓 StudyMate</h1>
<p>Plan, track and improve your college life</p></div>
""", unsafe_allow_html=True)

for key in DATA_KEYS:
    st.session_state.setdefault(key, [])
data = st.session_state


# ---------------- Helper functions ----------------
def attendance_advice(present, total, target):
    """Return a message about classes you can skip or must attend."""
    if total == 0:
        return "Enter your class count."
    if present * 100 >= target * total:
        skip = (present * 100 - target * total) // target
        return f"Safe. You can skip {skip} more class(es)."
    need = -(-(target * total - present * 100) // (100 - target))
    return f"Attend the next {need} class(es) to reach {target}%."


def calculate_sgpa(rows):
    """rows is a list of (credits, grade) pairs."""
    credits = sum(c for c, _ in rows)
    if credits == 0:
        return 0.0
    return sum(c * GRADE_POINTS[g] for c, g in rows) / credits


def delete_item(key, index):
    data[key].pop(index)


def toggle_task(index):
    data["tasks"][index]["done"] = not data["tasks"][index]["done"]


# ---------------- Pages ----------------
def dashboard_page():
    st.subheader("Overview")
    pending = sum(not t["done"] for t in data.tasks)
    done = len(data.tasks) - pending
    hours = sum(s["hours"] for s in data.study)
    spent = sum(e["amount"] for e in data.expenses)

    cols = st.columns(4)
    cols[0].metric("Pending tasks", pending)
    cols[1].metric("Completed tasks", done)
    cols[2].metric("Study hours", f"{hours:.1f}")
    cols[3].metric("Money spent", f"₹{spent:,.0f}")

    if data.tasks:
        st.write("Task progress")
        st.progress(done / len(data.tasks))

    left, right = st.columns(2)
    with left:
        st.write("**Study hours by subject**")
        if data.study:
            frame = pd.DataFrame(data.study)
            st.bar_chart(frame.groupby("subject")["hours"].sum())
        else:
            st.info("Add entries in Study Tracker.")
    with right:
        st.write("**Expenses by category**")
        if data.expenses:
            frame = pd.DataFrame(data.expenses)
            st.bar_chart(frame.groupby("category")["amount"].sum())
        else:
            st.info("Add entries in Expenses.")


def tasks_page():
    st.subheader("Task Manager")
    with st.form("task_form", clear_on_submit=True):
        title = st.text_input("Task")
        c1, c2 = st.columns(2)
        priority = c1.selectbox("Priority", list(PRIORITY_ORDER))
        due = c2.date_input("Due date", date.today())
        if st.form_submit_button("Add task") and title.strip():
            data.tasks.append({"title": title.strip(), "priority": priority,
                               "due": due.isoformat(), "done": False})

    if not data.tasks:
        st.info("No tasks yet.")
        return

    ordered = sorted(
        enumerate(data.tasks),
        key=lambda item: (item[1]["done"],
                          PRIORITY_ORDER[item[1]["priority"]],
                          item[1]["due"]))
    for index, task in ordered:
        c1, c2, c3 = st.columns([6, 2, 1])
        late = not task["done"] and task["due"] < date.today().isoformat()
        c1.checkbox(f"{task['title']} ({task['priority']})",
                    value=task["done"], key=f"task_{index}_{task['title']}",
                    on_change=toggle_task, args=(index,))
        c2.write(f"{'⚠️ Overdue' if late else '📅'} {task['due']}")
        c3.button("🗑️", key=f"del_task_{index}",
                  on_click=delete_item, args=("tasks", index))


def attendance_page():
    st.subheader("Attendance Calculator")
    c1, c2, c3 = st.columns(3)
    total = c1.number_input("Total classes", 0, 1000, 40)
    present = c2.number_input("Classes attended", 0, 1000, 32)
    target = c3.slider("Required %", 50, 95, 75)
    if present > total:
        st.error("Attended classes cannot be more than total classes.")
        return
    percent = present / total * 100 if total else 0
    st.metric("Current attendance", f"{percent:.2f}%")
    st.progress(percent / 100)
    message = attendance_advice(present, total, target)
    if percent >= target:
        st.success(message)
    else:
        st.warning(message)


def gpa_page():
    st.subheader("SGPA and CGPA Calculator")
    count = st.number_input("Number of subjects", 1, 12, 5)
    rows = []
    for i in range(int(count)):
        c1, c2 = st.columns(2)
        credits = c1.number_input(f"Subject {i + 1} credits", 1, 6, 3,
                                  key=f"credit_{i}")
        grade = c2.selectbox(f"Subject {i + 1} grade", list(GRADE_POINTS),
                             key=f"grade_{i}")
        rows.append((credits, grade))
    sgpa = calculate_sgpa(rows)
    st.metric("SGPA", f"{sgpa:.2f}")

    st.divider()
    c1, c2 = st.columns(2)
    previous = c1.number_input("Previous CGPA", 0.0, 10.0, 8.0, 0.1)
    semesters = c2.number_input("Semesters completed before this", 0, 7, 4)
    cgpa = (previous * semesters + sgpa) / (semesters + 1)
    st.metric("Estimated CGPA", f"{cgpa:.2f}")
    st.caption("Estimate assumes equal credits in every semester.")


def study_page():
    st.subheader("Study Tracker")
    with st.form("study_form", clear_on_submit=True):
        subject = st.text_input("Subject")
        hours = st.number_input("Hours studied", 0.5, 16.0, 1.0, 0.5)
        if st.form_submit_button("Save") and subject.strip():
            data.study.append({"date": date.today().isoformat(),
                               "subject": subject.strip().title(),
                               "hours": hours})
    if data.study:
        st.dataframe(pd.DataFrame(data.study), hide_index=True,
                     use_container_width=True)
        st.button("Remove last entry", on_click=delete_item,
                  args=("study", len(data.study) - 1))


def expenses_page():
    st.subheader("Expense Tracker")
    budget = st.number_input("Monthly budget (₹)", 0, 100000, 3000, 500)
    with st.form("expense_form", clear_on_submit=True):
        item = st.text_input("Item")
        c1, c2 = st.columns(2)
        amount = c1.number_input("Amount (₹)", 1, 100000, 50)
        category = c2.selectbox("Category", EXPENSE_TYPES)
        if st.form_submit_button("Add expense") and item.strip():
            data.expenses.append({"date": date.today().isoformat(),
                                  "item": item.strip(),
                                  "category": category, "amount": amount})
    spent = sum(e["amount"] for e in data.expenses)
    st.metric("Balance left", f"₹{budget - spent:,.0f}")
    if spent > budget:
        st.error("You have crossed your budget.")
    if data.expenses:
        frame = pd.DataFrame(data.expenses)
        st.dataframe(frame, hide_index=True, use_container_width=True)
        st.download_button("Download CSV", frame.to_csv(index=False),
                           "expenses.csv", "text/csv")
        st.button("Remove last expense", on_click=delete_item,
                  args=("expenses", len(data.expenses) - 1))


def timer_page():
    st.subheader("Focus Timer (Pomodoro)")
    minutes = st.slider("Minutes", 1, 60, 25)
    components.html(f"""
    <div style="text-align:center;font-family:sans-serif;color:#14b8a6">
      <h1 id="clock" style="font-size:72px;margin:10px">{minutes}:00</h1>
      <button onclick="start()">Start</button>
      <button onclick="pause()">Pause</button>
      <button onclick="reset()">Reset</button>
    </div>
    <script>
      const full = {minutes} * 60;
      let left = full, timer = null, end = 0;
      function show() {{
        const m = Math.floor(left / 60);
        const s = String(left % 60).padStart(2, "0");
        document.getElementById("clock").textContent =
          left > 0 ? m + ":" + s : "Break time!";
      }}
      function pause() {{ clearInterval(timer); timer = null; }}
      function reset() {{ pause(); left = full; show(); }}
      function start() {{
        if (timer || left <= 0) return;
        end = Date.now() + left * 1000;
        timer = setInterval(() => {{
          left = Math.max(0, Math.round((end - Date.now()) / 1000));
          show();
          if (left === 0) pause();
        }}, 250);
      }}
    </script>
    """, height=200)
    st.caption("The timer resets if you leave this page.")


def notes_page():
    st.subheader("Quick Notes")
    with st.form("note_form", clear_on_submit=True):
        title = st.text_input("Title")
        body = st.text_area("Note")
        if st.form_submit_button("Save note") and title.strip():
            data.notes.append({"title": title.strip(), "body": body})

    search = st.text_input("🔍 Search notes").lower()
    for index, note in enumerate(data.notes):
        if search in (note["title"] + note["body"]).lower():
            with st.expander(note["title"]):
                st.text(note["body"])
                st.download_button("Download", note["body"],
                                   f"note_{index + 1}.txt",
                                   key=f"down_{index}")
                st.button("Delete", key=f"del_note_{index}",
                          on_click=delete_item, args=("notes", index))


def quiz_page():
    st.subheader("CS Quick Quiz")
    with st.form("quiz_form"):
        answers = [st.radio(question, options, index=None, key=f"quiz_{i}")
                   for i, (question, options, _) in enumerate(QUIZ)]
        submitted = st.form_submit_button("Check score")
    if submitted:
        score = sum(a == q[2] for a, q in zip(answers, QUIZ))
        st.success(f"You scored {score} out of {len(QUIZ)}")
        for answer, (question, _, correct) in zip(answers, QUIZ):
            if answer != correct:
                st.write(f"❌ {question} Correct answer: **{correct}**")
        if score == len(QUIZ):
            st.balloons()


def backup_page():
    st.subheader("Backup and Restore")
    st.write("Data is cleared on page refresh, so download a backup.")
    backup = json.dumps({key: data[key] for key in DATA_KEYS}, indent=2)
    st.download_button("⬇️ Download backup", backup,
                       "studymate_backup.json", "application/json")
    file = st.file_uploader("Upload a backup file", type="json")
    if file and st.button("Restore data"):
        try:
            loaded = json.loads(file.getvalue())
            if not all(isinstance(loaded[k], list) for k in DATA_KEYS):
                raise ValueError("Wrong format")
            for key in DATA_KEYS:
                data[key] = loaded[key]
            st.success("Data restored.")
        except (ValueError, KeyError, TypeError):
            st.error("This is not a valid StudyMate backup.")


PAGES = {
    "🏠 Dashboard": dashboard_page,
    "✅ Tasks": tasks_page,
    "📊 Attendance": attendance_page,
    "🎯 SGPA / CGPA": gpa_page,
    "📚 Study Tracker": study_page,
    "💰 Expenses": expenses_page,
    "⏱️ Focus Timer": timer_page,
    "📝 Notes": notes_page,
    "🧠 Quiz": quiz_page,
    "💾 Backup": backup_page,
}

choice = st.sidebar.radio("Menu", list(PAGES))
PAGES[choice]()