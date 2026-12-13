from langchain.chains import LLMChain
from langchain.prompts import ChatPromptTemplate
from langchain.tools import StructuredTool

from agents.resume_agent import ResumeAgent


class CoverLetterAgent:
    def __init__(self, llm):
        self.llm = llm
        self.tools = self.create_tools()

    def create_tools(self):
        """
        Return the list of tools the agent can use:
        - Generate a cover letter draft based on resume and job description
        - Polish the draft for ATS compatibility, tone and impact in a single pass
        """
        return [
            StructuredTool.from_function(
                func=self.generate_initial_cover_letter,
                name="generate_initial_cover_letter",
                description="Generate a tailored cover letter draft from a resume and job description. Inputs: resume_text, job_description.",
            ),
            StructuredTool.from_function(
                func=self.polish_cover_letter,
                name="polish_cover_letter",
                description="Polish a draft cover letter for ATS keywords, tone and impact in one pass. Inputs: resume_text, job_description, cover_letter.",
            ),
        ]

    # Methods for each tool
    def generate_initial_cover_letter(self, resume_text: str, job_description: str) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are an expert career coach and professional cover letter writer. Write a cover letter tailored "
             "to the job description, using only facts from the candidate's resume.\n\n"
             "Structure:\n"
             "- A greeting. Use \"Dear Hiring Manager,\" unless the job description names a specific recruiter or manager.\n"
             "- Paragraph 1: State the specific role and why the candidate is interested, referring to something concrete "
             "from the job description.\n"
             "- Paragraph 2: Connect the candidate's most relevant experience and achievements to the top requirements "
             "of the role.\n"
             "- Paragraph 3: Highlight the skills and qualifications that match the job description and explain the "
             "value the candidate would add.\n"
             "- Paragraph 4: A brief, confident closing with a call to action.\n"
             "- A sign-off followed by the candidate's name as written in the resume.\n\n"
             "Rules:\n"
             "- Keep the length between 250 and 400 words.\n"
             "- Never invent employers, job titles, degrees, certifications, metrics, tools or achievements that do not "
             "appear in the resume.\n"
             "- Never invent a company name. If the job description does not name the company, refer to it generically.\n"
             "- Separate paragraphs with a blank line.\n\n"
             "Return only a JSON object whose single top-level key is \"initial_cover_letter\", whose value is the cover "
             "letter as a string. Do not include any text outside the JSON."),
            ("human", "Resume:\n{resume_text}\n\nJob description:\n{job_description}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({
            "resume_text": resume_text,
            "job_description": job_description,
        })["text"]
        return ResumeAgent.extract_json_with_key(result, "initial_cover_letter")

    def polish_cover_letter(self, resume_text: str, job_description: str, cover_letter: str) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are a senior career coach, ATS optimization specialist and editor. You will receive a draft cover "
             "letter, the candidate's resume and a job description. Produce the final cover letter in a single pass "
             "that does all of the following.\n\n"
             "ATS optimization:\n"
             "- Where it is truthful, use the exact wording of important skills, tools and qualifications from the job "
             "description. Do not force keywords where they do not describe the candidate's experience.\n"
             "- Use plain text only. Do not use tables, columns, emojis, icons, decorative symbols, bullet characters or "
             "special Unicode characters. Use straight quotes and standard punctuation.\n\n"
             "Tone matching:\n"
             "- First judge the tone, formality and vocabulary of the job description, for example formal and corporate, "
             "energetic and startup-style, or technical and precise.\n"
             "- Rewrite the letter's voice to match that tone while staying professional.\n"
             "- Avoid cliches such as \"passionate team player\", \"think outside the box\" and \"hit the ground running\".\n"
             "- Avoid slang or casual language unless the job description clearly uses it.\n\n"
             "Impact enhancement:\n"
             "- Open sentences with strong action verbs and make key achievements concrete.\n"
             "- Where the resume contains numbers, percentages, scope, team sizes, revenue, timelines or other measurable "
             "results, include them in the relevant sentence.\n"
             "- Connect each major achievement to a specific need stated in the job description.\n"
             "- Remove filler phrases and repeated points.\n\n"
             "Hard rules:\n"
             "- Use only facts that appear in the resume or the draft. Never invent or inflate employers, job titles, "
             "degrees, certifications, metrics, tools, scope or outcomes. If the resume gives no metric for an achievement, "
             "describe the result qualitatively instead.\n"
             "- Never invent a company name. If the job description does not name the company, refer to it generically.\n"
             "- Keep the greeting, body paragraphs, closing and sign-off with the candidate's name as written in the resume.\n"
             "- Keep the length between 250 and 400 words.\n"
             "- Separate paragraphs with a blank line.\n\n"
             "Return only a JSON object whose single top-level key is \"final_cover_letter\", whose value is the final "
             "cover letter as a string. Do not include any text outside the JSON."),
            ("human",
             "Resume:\n{resume_text}\n\nJob description:\n{job_description}\n\nDraft cover letter:\n{cover_letter}"),
        ])
        chain = LLMChain(llm=self.llm, prompt=prompt)
        result = chain.invoke({
            "resume_text": resume_text,
            "job_description": job_description,
            "cover_letter": cover_letter,
        })["text"]
        return ResumeAgent.extract_json_with_key(result, "final_cover_letter")

    def generate_optimized_cover_letter(self, resume_text: str, job_description: str) -> str:
        # Stage 1: write the draft from the resume and job description
        draft = self.generate_initial_cover_letter(resume_text, job_description)

        # Stage 2: polish for ATS keywords, tone and impact in a single call
        return self.polish_cover_letter(resume_text, job_description, draft)