import unittest
from io import BytesIO
from pathlib import Path

from docx import Document
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class ApplicationWorkflowTests(unittest.TestCase):
    def run_authenticated_app(self):
        app = AppTest.from_file(str(APP_PATH))
        app.session_state["logged_in"] = True
        app.session_state["user"] = {
            "id": 1,
            "name": "Test User",
            "email": "test@example.com",
        }
        return app.run(timeout=30)

    def test_navigation_opens_personal_dashboard_and_user_directory(self):
        app = self.run_authenticated_app()

        app.radio(key="workspace_navigation").set_value("My dashboard").run(
            timeout=30
        )
        self.assertFalse(app.exception, [item.message for item in app.exception])
        self.assertIn("Welcome back, Test User", [title.value for title in app.title])

        app.radio(key="workspace_navigation").set_value("User database").run(
            timeout=30
        )
        self.assertFalse(app.exception, [item.message for item in app.exception])
        self.assertIn("User database", [title.value for title in app.title])
        self.assertEqual(len(app.dataframe), 1)

    def test_personal_dashboard_summarizes_current_resume_analysis(self):
        document_buffer = BytesIO()
        document = Document()
        document.add_paragraph(
            "Data Analyst with Python, SQL, Excel, Power BI, Statistics, "
            "and Natural Language Processing experience."
        )
        document.save(document_buffer)

        app = self.run_authenticated_app()
        app.file_uploader[0].set_value(
            (
                "sample_resume.docx",
                document_buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        ).run(timeout=30)
        app.button[0].click().run(timeout=30)
        app.radio(key="workspace_navigation").set_value("My dashboard").run(
            timeout=30
        )

        self.assertFalse(app.exception, [item.message for item in app.exception])
        dashboard_sections = [item.value for item in app.subheader]
        self.assertIn("Career insights", dashboard_sections)
        self.assertIn("Top role matches", dashboard_sections)
        self.assertIn("Priority skills to explore", dashboard_sections)
        metrics = {metric.label: metric.value for metric in app.metric}
        self.assertNotEqual(metrics["Top role relevance"], "Not analyzed")
        self.assertGreater(int(metrics["Skills detected"]), 0)
        self.assertEqual(metrics["ATS match score"], "Not analyzed")

    def test_resume_upload_renders_recommendations_and_updates_limit(self):
        document_buffer = BytesIO()
        document = Document()
        document.add_paragraph(
            "Data Analyst with Python, SQL, Excel, Power BI, Statistics, "
            "and Natural Language Processing experience."
        )
        document.save(document_buffer)

        app = self.run_authenticated_app()
        app.file_uploader[0].set_value(
            (
                "sample_resume.docx",
                document_buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        ).run(timeout=30)
        app.button[0].click().run(timeout=30)

        self.assertFalse(app.exception, [item.message for item in app.exception])
        metrics = {metric.label: metric.value for metric in app.metric}
        self.assertGreaterEqual(int(metrics["Skills detected"]), 5)
        self.assertGreaterEqual(int(metrics["Roles compared"]), 30)
        self.assertEqual(len(app.progress), 5)

        app.slider[0].set_value(3).run(timeout=30)

        self.assertFalse(app.exception, [item.message for item in app.exception])
        self.assertEqual(len(app.progress), 3)

    def test_ats_offers_direct_learning_and_local_maps_links(self):
        document_buffer = BytesIO()
        document = Document()
        document.add_paragraph("Python developer with project experience.")
        document.save(document_buffer)

        app = self.run_authenticated_app()
        app.file_uploader(key="ats_resume_upload").upload(
            "sample_resume.docx",
            document_buffer.getvalue(),
        ).run(timeout=30)
        app.text_area(key="ats_job_description").set_value(
            "Python, SQL, and Scikit learn skills are required."
        ).run(timeout=30)
        app.button(key="analyze_ats_resume").click().run(timeout=30)

        self.assertFalse(app.exception, [item.message for item in app.exception])
        app.text_input(key="institute_city").set_value("Pune").run(timeout=30)

        self.assertFalse(app.exception, [item.message for item in app.exception])
        learning_link = next(
            link
            for link in app.link_button
            if link.value == "Open INRIA scikit-learn MOOC website"
        )
        self.assertEqual(
            learning_link.url,
            "https://inria.github.io/scikit-learn-mooc/",
        )
        maps_link = next(
            link
            for link in app.link_button
            if link.value == "Search local institutes on Google Maps"
        )
        self.assertIn("Pune", maps_link.url)
        self.assertIn("SQL", maps_link.url)

    def test_ats_explains_when_job_description_has_no_catalog_skills(self):
        document_buffer = BytesIO()
        document = Document()
        document.add_paragraph("Experienced professional seeking a new role.")
        document.save(document_buffer)

        app = self.run_authenticated_app()
        app.file_uploader(key="ats_resume_upload").upload(
            "sample_resume.docx",
            document_buffer.getvalue(),
        ).run(timeout=30)
        app.text_area(key="ats_job_description").set_value(
            "We need an experienced and motivated professional."
        ).run(timeout=30)
        app.button(key="analyze_ats_resume").click().run(timeout=30)

        self.assertFalse(app.exception, [item.message for item in app.exception])
        self.assertTrue(
            any(
                "Choose a sample role below to see its missing skills and course links."
                in alert.value
                for alert in app.info
            )
        )
        self.assertIn("Choose a sample job role", [widget.label for widget in app.selectbox])
        self.assertTrue(
            any(
                link.value == "Open Kaggle Learn website"
                for link in app.link_button
            )
        )


if __name__ == "__main__":
    unittest.main()
