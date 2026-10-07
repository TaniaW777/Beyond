"""ONE controlled real-Groq integration test for Phase 2A. No web discovery,
no search budget. Reports model, latency, tokens, validity."""
import json, sys, time
sys.path.insert(0, "."); sys.path.insert(0, "..")
from app.config import load_settings
from app.llm.groq import build_chain_from_config
from app.analysis.profile_analyzer import ProfileAnalyzer, AnalysisError
from app.schemas import ProfileInput

s = load_settings(); s.validate()
chain = build_chain_from_config(s.llm_chain, s.groq_api_key)

profile = ProfileInput(
    current_degree_program="BSc Computer Science, final year",
    university_institution="University of Nairobi",
    expected_graduation_date="July/August 2027",
    country="Kenya",
    field_of_study="Computer Science",
    academic_record="GPA ~3.7/4.0",
    technical_skills=["Python", "TensorFlow", "SQL", "git"],
    projects=["Crop-disease detection app (national hackathon winner, TensorFlow)",
              "ETL pipelines during internship"],
    work_internship_experience="6-month internship at a Nairobi fintech (Python/ETL); Teaching assistant for Data Structures (2 semesters)",
    leadership_community_experience="Led a 4-person hackathon team; mentors first-year students in coding club",
    achievements_awards=["National hackathon winner (crop-disease detection)"],
    career_goals=["Fully funded Master's in ML/AI abroad with strong industry links",
                  "Then applied ML career in East Africa"],
    target_degree="Master's",
    target_fields_specializations=["Machine Learning", "AI", "Data Science"],
    preferred_study_locations=["Abroad (open)"],
    funding_requirements="Fully funded (tuition + living)",
    personal_story_background="First-generation university student from Kisumu; no publications yet.",
    research_experience=None,
)

class TimingChain:
    def __init__(self, c): self.c = c
    def complete(self, *a, **k):
        t0 = time.time(); r = self.c.complete(*a, **k)
        r.latency_s = time.time() - t0
        print(f"[call] provider={r.provider} latency={r.latency_s:.1f}s "
              f"tokens={r.prompt_tokens}in/{r.completion_tokens}out trail={r.error_trail}")
        return r

t0 = time.time()
try:
    a = ProfileAnalyzer(chain).analyze(profile)
except AnalysisError as e:
    print("FAILED:", e); sys.exit(1)
wall = time.time() - t0
out = a.model_dump(mode="json")
print(f"\n=== wall={wall:.1f}s model_chain_used={a.provider} valid=TRUE ===")
print(json.dumps(out, indent=2, ensure_ascii=False))
