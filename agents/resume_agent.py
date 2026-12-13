import json
import re
from typing import Any, Dict, List

from langchain.chains import LLMChain
from langchain.prompts import ChatPromptTemplate
from langchain.tools import StructuredTool


class ResumeAgent:

    def __init__(self, llm):
        self.llm = llm
        self.tools = self.create_tools()

    def create_tools(self) -> List[StructuredTool]:
        """
        Return the list of tools the agent can use:
        - Extract skills from the resume
        - Extract experience from the resume
        - Analyze the job requirements from the job description
        - Generate tailored bullet points for the resume
        - Calculate the fit score between resume and job description
        - Refine the analysis results for better accuracy
        """
        return [
            StructuredTool.from_function(
                func=self.extract_skills,
                name="extract_skills",
                description="Extract the skills from a resume. Input: resume_text.",
            ),
            StructuredTool.from_function(
                func=self.extract_experience,
                name="extract_experience",
                description="Extract the work experience from a resume. Input: resume_text.",
            ),
            StructuredTool.from_function(
                func=self.analyze_job_requirements,
                name="analyze_job_requirements",
                description="Analyze the requirements in a job description. Input: job_description.",
            ),
            StructuredTool.from_function(
                func=self.generate_tailored_bullet_points,
                name="generate_tailored_bullet_points",
                description="Generate resume bullet points tailored to a job. Inputs: resume_text, job_description.",
            ),
            StructuredTool.from_function(
                func=self.calculate_fit_score,
                name="calculate_fit_score",
                description="Calculate how well a resume fits a job. Inputs: resume_text, job_description.",
            ),
            StructuredTool.from_function(
                func=self.refine_analysis_results,
                name="refine_analysis_results",
                description="Refine an analysis result for accuracy. Inputs: analysis_results, job_description.",
            ),
        ]

    # Methods for each tool
    def extract_skills(self, resume_text: str) -> Dict:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert resume analyst. Identify every skill in the resume, grouped into "
             "technical_skills, soft_skills, tools_and_technologies and certifications, each a list of strings. "
             "Return only a JSON object whose single top-level key is \"skills_analysis\", whose value is that "
             "grouped object. Do not include any text outside the JSON."),
            ("human", "Resume:\n{resume_text}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({"resume_text": resume_text})["text"]
        return self.extract_json_with_key(result, "skills_analysis")

    def extract_experience(self, resume_text: str) -> List[Dict]:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert resume analyst. List each work experience in the resume as an object with the "
             "keys job_title, company, duration, responsibilities (list of strings) and achievements (list of "
             "strings). Return only a JSON object whose single top-level key is \"experience_analysis\", whose "
             "value is the list of these objects. Do not include any text outside the JSON."),
            ("human", "Resume:\n{resume_text}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({"resume_text": resume_text})["text"]
        return self.extract_json_with_key(result, "experience_analysis")

    def analyze_job_requirements(self, job_description: str) -> Dict:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert recruiter. Analyze the job description and extract required_skills, "
             "preferred_skills, responsibilities, qualifications and keywords, each a list of strings. "
             "Return only a JSON object whose single top-level key is \"job_requirements\", whose value is that "
             "object. Do not include any text outside the JSON."),
            ("human", "Job description:\n{job_description}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({"job_description": job_description})["text"]
        return self.extract_json_with_key(result, "job_requirements")

    def generate_tailored_bullet_points(self, resume_text: str, job_description: str) -> List[str]:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert resume writer. Write 5 to 8 resume bullet points that tailor the candidate's "
             "existing experience to the job description. Start each bullet with a strong action verb, include "
             "measurable results where the resume supports them, and never invent facts, employers or skills "
             "the resume does not contain. Return only a JSON object whose single top-level key is "
             "\"tailored_bullet_points\", whose value is a list of strings. Do not include any text outside the JSON."),
            ("human", "Resume:\n{resume_text}\n\nJob description:\n{job_description}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({
            "resume_text": resume_text,
            "job_description": job_description,
        })["text"]
        return self.extract_json_with_key(result, "tailored_bullet_points")

    def calculate_fit_score(self, resume_text: str, job_description: str) -> Dict:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert recruiter. Compare the resume with the job description and return an object with "
             "the keys score (integer from 0 to 100), matched_skills (list of strings), missing_skills (list of "
             "strings) and summary (a short string explaining the score). Return only a JSON object whose single "
             "top-level key is \"fit_score\", whose value is that object. Do not include any text outside the JSON."),
            ("human", "Resume:\n{resume_text}\n\nJob description:\n{job_description}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({
            "resume_text": resume_text,
            "job_description": job_description,
        })["text"]
        return self.extract_json_with_key(result, "fit_score")

    def refine_analysis_results(self, analysis_results: Dict, job_description: str) -> Dict:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are a quality reviewer for resume analyses. Check the analysis for inconsistencies, "
             "unsupported claims, and a fit score that does not match its matched and missing skills. Correct "
             "any problems and keep the same structure. Return only a JSON object whose single top-level key is "
             "\"refined_analysis\", whose value is the corrected analysis. Do not include any text outside the JSON."),
            ("human", "Job description:\n{job_description}\n\nAnalysis:\n{analysis_results}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({
            "analysis_results": json.dumps(analysis_results, indent=2, ensure_ascii=False),
            "job_description": job_description,
        })["text"]
        return self.extract_json_with_key(result, "refined_analysis")

    @staticmethod
    def extract_json_with_key(text: str, required_key: str) -> Any:
        """
        Extract the JSON object from the LLM output and return the value stored under required_key.
        """
        # Remove reasoning blocks (<think>...</think>) and markdown code fences
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        cleaned = re.sub(r"```(?:json)?", "", cleaned).strip()

        # Isolate the JSON object
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end < start:
            raise ValueError("No JSON object found in the LLM response.")
        candidate = cleaned[start:end + 1]

        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            # Fall back to removing trailing commas, a common LLM mistake
            data = json.loads(re.sub(r",\s*([}\]])", r"\1", candidate))

        if required_key not in data:
            raise KeyError(f"Key '{required_key}' is missing from the LLM response.")
        return data[required_key]

    def analyze_resume(self, resume_text: str, job_description: str) -> Dict:
        """
        Analyze the resume and job description to provide a comprehensive analysis.
        The refinement pass is intentionally skipped to reduce output tokens per run.
        Call refine_analysis_results separately if you need an extra accuracy check.
        """
        return {
            "skills_analysis": self.extract_skills(resume_text),
            "experience_analysis": self.extract_experience(resume_text),
            "job_requirements": self.analyze_job_requirements(job_description),
            "tailored_bullet_points": self.generate_tailored_bullet_points(resume_text, job_description),
            "fit_score": self.calculate_fit_score(resume_text, job_description),
        }