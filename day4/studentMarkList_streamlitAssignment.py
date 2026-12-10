
import streamlit as st
import html

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Student Grade System",
    page_icon="🎓",
    layout="wide"
)


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #ffffff;
}

.block-container {
    margin-top:20px;
    padding-top: 0.5rem;
    padding-bottom: 2rem;
    max-width: 100%;
}

/* Hide Enter key helper text */
div[data-testid="InputInstructions"] {
    display: none !important;
}

/* Header */
.header {
    background-color: #0860B9;
    color: white;
    padding: 16px 25px;
    display: flex;
    align-items: center;
    gap: 20px;
    margin: -8px -1rem 16px -1rem;
}

.header-icon {
    font-size: 42px;
    border-right: 3px solid white;
    padding-right: 20px;
}

.header-title {
    font-size: 34px;
    font-weight: 750;
    color: white;
}

/* Section titles */
.section-title {
    font-size: 22px;
    font-weight: 750;
    color: #101a3b;
    margin-bottom: 15px;
}

/* Cards */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border: 1.5px solid #4A9BFA;
    border-radius: 15px;
    padding: 12px;
    background-color: white;
}

/* Input labels */
.stTextInput label {
    color: #101a3b;
    font-weight: 650;
}

/* Input fields */
.stTextInput input {
    border: 1.5px solid #A5C5EB;
    border-radius: 9px;
    min-height: 42px;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button {
    border-radius: 9px;
    font-weight: 650;
    min-height: 42px;
}

.stFormSubmitButton button[kind="primary"] {
    background-color: #0860B9;
    color: white;
    border: 1px solid #0860B9;
}

.stButton button {
    border: 1.5px solid #1685FF;
}

/* Grade */
.grade-value {
    font-size: 36px;
    font-weight: 800;
    color: #101A3B;
    text-align: center;
    padding: 15px 0;
}

/* Metrics */
.metric-label {
    color: #475569;
    font-size: 15px;
}

.metric-value {
    font-size: 23px;
    font-weight: 750;
    color: #101A3B;
    margin-top: 5px;
}

/* Status */
.pass-status {
    color: #15803D;
    background-color: #DCFCE7;
    display: inline-block;
    padding: 6px 13px;
    border-radius: 8px;
    font-weight: 750;
}

.fail-status {
    color: #DC2626;
    background-color: #FEE2E2;
    display: inline-block;
    padding: 6px 13px;
    border-radius: 8px;
    font-weight: 750;
}

/* Grade scale */
.grade-scale {
    background-color: #D9EEFF;
    color: #101A3B;
    display: inline-block;
    padding: 8px 15px;
    border-radius: 9px;
    font-size: 14px;
    margin-top: 18px;
}

/* Grade badges */
.grade-badge {
    display: inline-block;
    min-width: 38px;
    text-align: center;
    padding: 5px 10px;
    border-radius: 7px;
    font-weight: 750;
}

.grade-A {
    background: #C7F3D2;
    color: #166534;
}

.grade-B {
    background: #BDE3FF;
    color: #0754A6;
}

.grade-C {
    background: #FEF3C7;
    color: #92400E;
}

.grade-D {
    background: #FDE68A;
    color: #92400E;
}

.grade-E,
.grade-F {
    background: #FEE2E2;
    color: #991B1B;
}

/* Report table */
.report-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
    color: #101A3B;
}

.report-table th {
    background: #D5EDFF;
    color: #101A3B;
    padding: 12px 8px;
    text-align: center;
    font-weight: 750;
    white-space: nowrap;
}

.report-table th:first-child {
    border-radius: 8px 0 0 8px;
}

.report-table th:last-child {
    border-radius: 0 8px 8px 0;
}

.report-table td {
    padding: 11px 8px;
    text-align: center;
    border-bottom: 1px solid #D5DCE5;
    white-space: nowrap;
}

.report-table td:nth-child(2) {
    text-align: left;
    font-weight: 650;
}

.report-status-pass {
    color: #15803D;
    font-weight: 700;
}

.report-status-fail {
    color: #DC2626;
    font-weight: 700;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# GRADE CALCULATION
# ==========================================

def get_grade(percentage):

    if percentage >= 90:
        return "A"
    elif percentage >= 80:
        return "B"
    elif percentage >= 70:
        return "C"
    elif percentage >= 50:
        return "D"
    elif percentage >= 35:
        return "E"
    else:
        return "F"


def get_grade_range(grade):

    ranges = {
        "A": "90% - 100%",
        "B": "80% - 89.99%",
        "C": "70% - 79.99%",
        "D": "50% - 69.99%",
        "E": "35% - 49.99%",
        "F": "Below 35%"
    }

    return ranges[grade]


# ==========================================
# SESSION STATE
# ==========================================

if "students" not in st.session_state:
    st.session_state.students = []

if "latest_student" not in st.session_state:
    st.session_state.latest_student = None

if "form_version" not in st.session_state:
    st.session_state.form_version = 0


# ==========================================
# HEADER
# ==========================================

st.markdown("""
<div class="header">
    <div class="header-icon">🎓</div>
    <div class="header-title">Student Grade System</div>
</div>
""", unsafe_allow_html=True)


# ==========================================
# STUDENT DETAILS FORM
# ==========================================

with st.container(border=True):

    st.markdown(
        '<div class="section-title">Enter Student Details & Marks</div>',
        unsafe_allow_html=True
    )

    version = st.session_state.form_version

    with st.form("student_form"):

        col1, col2, col3, col4, col5, col6 = st.columns(6)

        with col1:
            name = st.text_input(
                "Student Name",
                placeholder="",
                key=f"name_{version}"
            )

        with col2:
            english = st.text_input(
                "English",
                placeholder="",
                key=f"english_{version}"
            )

        with col3:
            tamil = st.text_input(
                "Tamil",
                placeholder="",
                key=f"tamil_{version}"
            )

        with col4:
            maths = st.text_input(
                "Maths",
                placeholder="",
                key=f"maths_{version}"
            )

        with col5:
            science = st.text_input(
                "Science",
                placeholder="",
                key=f"science_{version}"
            )

        with col6:
            social = st.text_input(
                "Social",
                placeholder="",
                key=f"social_{version}"
            )

        btn1, btn2, empty = st.columns([1, 0.75, 5])

        with btn1:
            calculate = st.form_submit_button(
                "Get Grade",
                type="primary",
                use_container_width=True
            )

        with btn2:
            reset = st.form_submit_button(
                "Reset",
                use_container_width=True
            )

    # --------------------------------------
    # RESET
    # --------------------------------------

    if reset:

        st.session_state.form_version += 1
        st.session_state.latest_student = None

        st.rerun()

    # --------------------------------------
    # CALCULATE GRADE
    # --------------------------------------

    if calculate:

        if not name.strip():

            st.error("Please enter student name.")

        else:

            subject_marks = {
                "English": english,
                "Tamil": tamil,
                "Maths": maths,
                "Science": science,
                "Social": social
            }

            marks = {}
            errors = []

            for subject, value in subject_marks.items():

                if not value.strip():

                    errors.append(
                        f"Enter {subject} marks."
                    )
                    continue

                try:

                    mark = int(value)

                    if mark < 0 or mark > 100:

                        errors.append(
                            f"{subject} marks must be between 0 and 100."
                        )

                    else:

                        marks[subject] = mark

                except ValueError:

                    errors.append(
                        f"{subject} marks must be a valid whole number."
                    )

            if errors:

                for error in errors:
                    st.error(error)

            else:

                total = sum(marks.values())

                percentage = round(total / 5, 2)

                grade = get_grade(percentage)

                status = (
                    "Passed"
                    if min(marks.values()) >= 35
                    else "Failed"
                )

                student = {
                    "Student Name": name.strip(),
                    **marks,
                    "Total": total,
                    "Percentage": percentage,
                    "Grade": grade,
                    "Status": status
                }

                st.session_state.students.append(student)

                st.session_state.latest_student = student

                st.success(
                    "Student details added successfully!"
                )

                # Clear all form fields after successful submission
                st.session_state.form_version += 1

                # Refresh the UI
                st.rerun()


# ==========================================
# GRADE DETAILS
# ==========================================

student = st.session_state.latest_student

if student:

    st.write("")

    with st.container(border=True):

        st.markdown(
            '<div class="section-title">Grade Details</div>',
            unsafe_allow_html=True
        )

        c1, c2, c3, c4, c5 = st.columns(
            [1.5, 1.2, 1.2, 1.2, 1.5]
        )

        with c1:

            st.markdown(
                f"""
                <div class="grade-value">
                    Grade: {student["Grade"]}
                </div>
                """,
                unsafe_allow_html=True
            )

        with c2:

            st.markdown(
                f"""
                <div class="metric-label">Total Marks</div>
                <div class="metric-value">
                    {student["Total"]} / 500
                </div>
                """,
                unsafe_allow_html=True
            )

        with c3:

            st.markdown(
                f"""
                <div class="metric-label"> Percentage</div>
                <div class="metric-value">
                    {student["Percentage"]}%
                </div>
                """,
                unsafe_allow_html=True
            )

        with c4:

            status_class = (
                "pass-status"
                if student["Status"] == "Passed"
                else "fail-status"
            )

            st.markdown(
                f"""
                <div class="metric-label">Status</div>
                <div style="margin-top:10px">
                    <span class="{status_class}">
                        {student["Status"]}
                    </span>
                </div>
                """,
                unsafe_allow_html=True
            )

        with c5:

            st.markdown(
                f"""
                <div class="metric-label">Grade Range</div>
                <div class="metric-value">
                    {get_grade_range(student["Grade"])}
                </div>
                """,
                unsafe_allow_html=True
            )

        st.markdown("""
        <div class="grade-scale">
            <b>Grade Scale:</b>
            A (90-100) &nbsp;|&nbsp;
            B (80-89) &nbsp;|&nbsp;
            C (70-79) &nbsp;|&nbsp;
            D (50-69) &nbsp;|&nbsp;
            E (35-49) &nbsp;|&nbsp;
            F (&lt;35)
        </div>
        """, unsafe_allow_html=True)


# ==========================================
# ALL STUDENT RECORDS
# ==========================================

st.write("")

with st.container(border=True):

    st.markdown(
        '<div class="section-title">All Student Marks & Grades</div>',
        unsafe_allow_html=True
    )

    if st.session_state.students:

        # Build HTML table without pandas

        rows = []

        for index, record in enumerate(
            st.session_state.students,
            start=1
        ):

            grade = record["Grade"]

            grade_class = f"grade-{grade}"

            status_class = (
                "report-status-pass"
                if record["Status"] == "Passed"
                else "report-status-fail"
            )

            row = f"""
            <tr>
                <td>{index}</td>
                <td>{html.escape(record["Student Name"])}</td>
                <td>{record["English"]}</td>
                <td>{record["Tamil"]}</td>
                <td>{record["Maths"]}</td>
                <td>{record["Science"]}</td>
                <td>{record["Social"]}</td>
                <td>{record["Total"]}</td>
                <td>{record["Percentage"]:.1f}%</td>
                <td>
                    <span class="grade-badge {grade_class}">
                        {grade}
                    </span>
                </td>
                <td>
                    <span class="{status_class}">
                        {record["Status"]}
                    </span>
                </td>
            </tr>
            """

            rows.append(row)

        table_html = """
        <div style="width:100%; overflow-x:auto;">
            <table class="report-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>STUDENT NAME</th>
                        <th>ENGLISH</th>
                        <th>TAMIL</th>
                        <th>MATHS</th>
                        <th>SCIENCE</th>
                        <th>SOCIAL</th>
                        <th>TOTAL (/500)</th>
                        <th>PERCENTAGE</th>
                        <th>GRADE</th>
                        <th>STATUS</th>
                    </tr>
                </thead>
                <tbody>
                    """ + "".join(rows) + """
                </tbody>
            </table>
        </div>
        """

        # IMPORTANT: Use st.html() instead of st.markdown()
        # to render HTML table correctly.

        st.html(table_html)

        st.caption(
            f"Total students: {len(st.session_state.students)}"
        )

    else:

        st.info(
            "No student records available. Add your first student!"
        )
