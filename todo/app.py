import calendar
import html
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import streamlit as st


DB_PATH = Path(__file__).with_name("todos.db")
WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"]


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def db_session():
    connection = connect_db()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_db():
    with db_session() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                completed INTEGER NOT NULL DEFAULT 0
            )
            """
        )


def fetch_todos(due_date):
    with db_session() as connection:
        return connection.execute(
            "SELECT id, title, due_date, completed FROM todos "
            "WHERE due_date = ? ORDER BY id",
            (due_date.isoformat(),),
        ).fetchall()


def fetch_all_counts(year, month):
    first_day = date(year, month, 1).isoformat()
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    with db_session() as connection:
        rows = connection.execute(
            "SELECT due_date, COUNT(*) AS total FROM todos "
            "WHERE due_date >= ? AND due_date < ? GROUP BY due_date",
            (first_day, next_month.isoformat()),
        ).fetchall()
    return {row["due_date"]: row["total"] for row in rows}


def clear_flash():
    st.session_state.pop("flash", None)


def add_todo():
    title = st.session_state.get("new_title", "").strip()
    due_date = st.session_state.get("new_due_date", st.session_state.selected_date)
    if not title:
        st.session_state.flash = ("warning", "할 일 제목을 적어 주세요.")
        return

    with db_session() as connection:
        connection.execute(
            "INSERT INTO todos (title, due_date) VALUES (?, ?)",
            (title, due_date.isoformat()),
        )
    st.session_state.selected_date = due_date
    st.session_state.calendar_month = date(due_date.year, due_date.month, 1)
    st.session_state.new_due_date = due_date
    st.session_state.new_title = ""
    clear_flash()


def select_date(selected):
    st.session_state.selected_date = selected
    st.session_state.new_due_date = selected
    clear_flash()


def change_month(offset):
    current = st.session_state.calendar_month
    month_index = current.month - 1 + offset
    year = current.year + month_index // 12
    month = month_index % 12 + 1
    new_month = date(year, month, 1)
    day = min(st.session_state.selected_date.day, calendar.monthrange(year, month)[1])
    st.session_state.calendar_month = new_month
    st.session_state.selected_date = date(year, month, day)
    st.session_state.new_due_date = st.session_state.selected_date


def show_today():
    today = date.today()
    st.session_state.calendar_month = date(today.year, today.month, 1)
    st.session_state.selected_date = today
    st.session_state.new_due_date = today


def toggle_todo(todo_id, is_completed):
    with db_session() as connection:
        connection.execute(
            "UPDATE todos SET completed = ? WHERE id = ?",
            (int(is_completed), todo_id),
        )


def start_edit(todo):
    st.session_state.edit_id = todo["id"]
    st.session_state[f"edit_title_{todo['id']}"] = todo["title"]
    st.session_state[f"edit_date_{todo['id']}"] = date.fromisoformat(todo["due_date"])
    st.session_state.edit_error = ""


def cancel_edit():
    st.session_state.edit_id = None
    st.session_state.edit_error = ""


def save_edit(todo_id, title, due_date):
    cleaned_title = title.strip()
    if not cleaned_title:
        st.session_state.edit_error = "할 일 제목을 적어 주세요."
        return False

    with db_session() as connection:
        connection.execute(
            "UPDATE todos SET title = ?, due_date = ? WHERE id = ?",
            (cleaned_title, due_date.isoformat(), todo_id),
        )
    st.session_state.selected_date = due_date
    st.session_state.calendar_month = date(due_date.year, due_date.month, 1)
    st.session_state.new_due_date = due_date
    st.session_state.edit_id = None
    st.session_state.edit_error = ""
    return True


def start_delete(todo):
    st.session_state.delete_id = todo["id"]


def cancel_delete():
    st.session_state.delete_id = None


def confirm_delete(todo_id):
    with db_session() as connection:
        connection.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    st.session_state.delete_id = None


@st.dialog("할 일 수정")
def edit_dialog(todo_id):
    with db_session() as connection:
        todo = connection.execute(
            "SELECT id, title, due_date FROM todos WHERE id = ?", (todo_id,)
        ).fetchone()
    if todo is None:
        st.session_state.edit_id = None
        st.rerun()
        return

    title_key = f"edit_title_{todo_id}"
    date_key = f"edit_date_{todo_id}"
    if st.session_state.get("edit_error"):
        st.warning(st.session_state.edit_error)
    with st.form(f"edit_form_{todo_id}"):
        st.text_input("할 일 제목", key=title_key)
        st.date_input("마감 날짜", key=date_key)
        save, cancel = st.columns(2)
        saved = save.form_submit_button("저장", type="primary", use_container_width=True)
        canceled = cancel.form_submit_button("취소", use_container_width=True)
    if saved:
        if save_edit(todo_id, st.session_state[title_key], st.session_state[date_key]):
            st.rerun()
        st.rerun()
    if canceled:
        cancel_edit()
        st.rerun()


@st.dialog("할 일 삭제")
def delete_dialog(todo_id):
    with db_session() as connection:
        todo = connection.execute(
            "SELECT title FROM todos WHERE id = ?", (todo_id,)
        ).fetchone()
    if todo is None:
        st.session_state.delete_id = None
        st.rerun()
        return

    st.write("이 할 일을 삭제할까요?")
    st.write(todo["title"])
    delete, cancel = st.columns(2)
    if delete.button("삭제", type="primary", use_container_width=True):
        confirm_delete(todo_id)
        st.rerun()
    if cancel.button("취소", use_container_width=True):
        cancel_delete()
        st.rerun()


def render_calendar(selected_date, today, todo_counts):
    month_start = st.session_state.calendar_month
    previous, month_title, following, today_column = st.columns([1.2, 1.5, 1.2, 0.8])
    previous.button("‹ 이전 달", on_click=change_month, args=(-1,), use_container_width=True)
    month_title.markdown(
        f"<h2 style='text-align:center; margin:0.25rem 0 0.75rem'>"
        f"{month_start.year}년 {month_start.month}월</h2>",
        unsafe_allow_html=True,
    )
    following.button("다음 달 ›", on_click=change_month, args=(1,), use_container_width=True)
    today_column.button("오늘", on_click=show_today, use_container_width=True)

    weekday_columns = st.columns(7)
    for column, weekday in zip(weekday_columns, WEEKDAYS):
        column.markdown(f"<div class='weekday'>{weekday}</div>", unsafe_allow_html=True)

    calendar_rows = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdayscalendar(
        month_start.year, month_start.month
    )
    for week_index, week in enumerate(calendar_rows):
        day_columns = st.columns(7)
        for day_index, (column, day_number) in enumerate(zip(day_columns, week)):
            if day_number == 0:
                column.button(
                    " ",
                    key=f"empty_{month_start}_{week_index}_{day_index}",
                    disabled=True,
                    use_container_width=True,
                )
                continue
            current = date(month_start.year, month_start.month, day_number)
            count = todo_counts.get(current.isoformat(), 0)
            label = str(day_number)
            if current == today:
                label += "\n오늘"
            if count:
                label += f"\n{count}개"
            column.button(
                label,
                key=f"day_{current.isoformat()}",
                type="primary" if current == selected_date else "secondary",
                on_click=select_date,
                args=(current,),
                use_container_width=True,
            )


def render_todo_list(selected_date):
    weekday = WEEKDAYS[(selected_date.weekday() + 1) % 7]
    st.markdown(f"## {selected_date.month}월 {selected_date.day}일({weekday}) 할 일")
    todos = fetch_todos(selected_date)
    completed_count = sum(todo["completed"] for todo in todos)
    st.write(f"완료 {completed_count}개 / 전체 {len(todos)}개")
    view = st.radio("보기", ["전체", "진행 중", "완료"], horizontal=True, key="todo_view")

    if not todos:
        st.info("이 날짜에는 할 일이 없습니다.")
        return

    if view == "진행 중":
        visible_todos = [todo for todo in todos if not todo["completed"]]
    elif view == "완료":
        visible_todos = [todo for todo in todos if todo["completed"]]
    else:
        visible_todos = todos

    if not visible_todos:
        if view == "완료":
            st.info("완료한 할 일이 없습니다.")
        else:
            st.info("진행 중인 할 일이 없습니다.")
        return

    for todo in visible_todos:
        checkbox_column, title_column, edit_column, delete_column = st.columns(
            [0.45, 4.4, 0.9, 0.9], vertical_alignment="center"
        )
        checkbox_column.checkbox(
            "완료",
            value=bool(todo["completed"]),
            key=f"completed_{todo['id']}",
            label_visibility="collapsed",
            on_change=toggle_todo,
            args=(todo["id"], not bool(todo["completed"])),
        )
        safe_title = html.escape(todo["title"])
        if todo["completed"]:
            title_column.markdown(
                f"<div class='todo-title completed'>{safe_title}</div>",
                unsafe_allow_html=True,
            )
        else:
            title_column.markdown(
                f"<div class='todo-title'>{safe_title}</div>", unsafe_allow_html=True
            )
        edit_column.button(
            "수정",
            key=f"edit_{todo['id']}",
            on_click=start_edit,
            args=(todo,),
            use_container_width=True,
        )
        delete_column.button(
            "삭제",
            key=f"delete_{todo['id']}",
            on_click=start_delete,
            args=(todo,),
            use_container_width=True,
        )


st.set_page_config(page_title="할 일", page_icon="✅", layout="wide")
initialize_db()

today = date.today()
st.session_state.setdefault("selected_date", today)
st.session_state.setdefault("calendar_month", date(today.year, today.month, 1))
st.session_state.setdefault("new_title", "")
st.session_state.setdefault("new_due_date", st.session_state.selected_date)
st.session_state.setdefault("edit_id", None)
st.session_state.setdefault("delete_id", None)
st.session_state.setdefault("edit_error", "")

st.markdown(
    """
    <style>
    .weekday { text-align: center; font-weight: 700; padding: 0.35rem 0; }
    [data-testid="stButton"] button { min-height: 3.7rem; height: auto; white-space: pre-wrap; }
    [data-testid="stButton"] button p { white-space: pre-wrap; line-height: 1.25; }
    .todo-title { white-space: normal; overflow-wrap: anywhere; padding: 0.35rem 0; }
    .todo-title.completed { color: #777; text-decoration: line-through; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("할 일")
if st.session_state.get("flash"):
    level, message = st.session_state.pop("flash")
    if level == "warning":
        st.warning(message)

with st.form("add_todo_form", clear_on_submit=False):
    title_column, date_column, add_column = st.columns([6, 2, 1])
    title_column.text_input("할 일 제목", key="new_title", placeholder="예: 3일차 실습 자료 미리 읽기")
    date_column.date_input("마감 날짜", key="new_due_date")
    add_column.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
    add_column.form_submit_button(
        "추가", type="primary", use_container_width=True, on_click=add_todo
    )

left, right = st.columns([1.45, 1], gap="large")
with left:
    counts = fetch_all_counts(
        st.session_state.calendar_month.year, st.session_state.calendar_month.month
    )
    render_calendar(st.session_state.selected_date, today, counts)
with right:
    render_todo_list(st.session_state.selected_date)

if st.session_state.edit_id is not None:
    edit_dialog(st.session_state.edit_id)
if st.session_state.delete_id is not None:
    delete_dialog(st.session_state.delete_id)
