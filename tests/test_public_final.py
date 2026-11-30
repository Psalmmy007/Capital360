"""Public runtime, approved evidence and complete fictional demonstration."""

import os
from pathlib import Path
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import streamlit as st
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT = ROOT / "public_intelligence" / "app.py"
if not ENTRYPOINT.exists():
    ENTRYPOINT = ROOT / "app.py"


class PublicFinalTest(unittest.TestCase):
    def test_original_mark_is_self_contained(self):
        mark = (ROOT / "assets" / "capital360-mark.svg").read_text(encoding="utf-8")
        self.assertIn("#5DE4AD", mark)
        self.assertEqual(len(ElementTree.fromstring(mark).findall(".//{http://www.w3.org/2000/svg}g/{http://www.w3.org/2000/svg}rect")), 3)
        self.assertNotIn("href=", mark)

    def test_public_demo_exports_current_figures_and_governance(self):
        app = AppTest.from_file(str(ENTRYPOINT), default_timeout=30).run()

        def click(label):
            next(button for button in app.button if button.label == label).click().run()
            self.assertFalse(app.exception)

        self.assertFalse(app.exception)
        for value in ("671,205", "$565,421,150", "$527,563,815", "4,489", "$5,039,000", "$160,350", "2.11 pp"):
            self.assertIn(value, [metric.value for metric in app.metric])
        self.assertEqual(len(app.get("plotly_chart")), 1)
        click("Assess a surveyed economy")
        self.assertEqual(app.selectbox(key="_intelligence_country").value, "NGA")
        self.assertIn("59.73%", [metric.value for metric in app.metric])
        self.assertEqual(len(app.get("plotly_chart")), 1)
        click("Continue to fictional use of proceeds")
        click("Screen fictional example")
        self.assertFalse(app.warning)
        headings = [header.value for header in app.header]
        self.assertIn("Preliminary assessment", headings)
        self.assertIn("Verification considerations", headings)
        copy = [item.value for item in app.markdown]
        self.assertIn(
            "This assessment highlights potential SDG 12 relevance based on the stated financing purpose and supporting excerpt. "
            "Final consideration should be based on institutional review and available evidence.",
            copy,
        )
        self.assertIn(
            "Review the financed activity, attributable spend, and supporting documentation before confirming eligibility or setting a monitoring target.",
            copy,
        )
        self.assertTrue(any(
            "Confirm the financed activity and supporting evidence before discussing eligibility or establishing a monitoring target."
            in item.proto.body for item in app.get("html")
        ))
        click("Continue to synthetic allocation")
        app.selectbox(key="_intelligence_scenario_market").select("Harbour District").run()
        app.number_input(key="_intelligence_budget_usd").set_value(12_000).run()
        app.selectbox(key="_intelligence_strategy").select("largest_first").run()
        self.assertEqual(len(app.get("plotly_chart")), 2)
        with patch("decision_workflow.st.download_button", wraps=st.download_button) as download:
            click("Continue to verification and reporting")
            select = next(item for item in app.selectbox if item.label == "Monitoring indicator")
            select.select("materials_recovered").run()
            next(item for item in app.number_input if item.label == "Baseline (kg)").set_value(100.0)
            next(item for item in app.number_input if item.label == "Proposed target (kg)").set_value(140.0)
            next(item for item in app.selectbox if item.label == "Reporting period").select("Monthly")
            next(item for item in app.text_input if item.label == "Proposed verification evidence").set_value("Material recovery logs and weighing records.")
            click("Save monitoring indicator")
            report = [call.args[1] for call in download.call_args_list if call.kwargs.get("key") == "download_decision_brief_public"][-1]
        for phrase in (
            "Executive summary", "Nigeria", "59.73%", "Harbour District", "12,000.00", "10,000.00", "2,000.00",
            "Complete gaps covered</dt><dd>2", "83.33%", "Materials recovered", "100</dd>", "140</dd>", "40 kg", "Monthly",
            "Waste operations lead", "Material recovery logs and weighing records.", "Evidence Assurance and Governance",
            "Human review required", "Independent human validation is pending", "fitted ML model is excluded", "Technical Traceability Appendix",
            "screening-decision-1.1.0", "findex-country-2024-v1", "sdg12-project-monitoring-1.0.0",
            "Capital360 synthetic scenario v1", "kiva-public-aggregate-v5-1", 'viewBox="0 0 64 64"',
        ):
            self.assertIn(phrase, report)
        self.assertNotIn("$145,425", report)
        output = os.environ.get("CAPITAL360_EXAMPLE_DIR")
        if output:
            (Path(output) / "capital360-decision-brief.html").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
