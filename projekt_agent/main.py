import asyncio
import os

from agents import Agent, OpenAIChatCompletionsModel, Runner
from agents.mcp import MCPServerStreamableHttp
from openai import AsyncOpenAI
from agents import function_tool, handoffs
from pydantic import BaseModel

from config import Settings

settings = Settings()
os.environ.setdefault("OPENAI_API_KEY", settings.openai_api_key)

def build_openai_client() -> AsyncOpenAI:
    api_key = settings.openai_api_key
    if settings.backend.lower() == "vllm":
        # vLLM zwykle akceptuje dowolny klucz i endpoint kompatybilny z OpenAI.
        api_key = "EMPTY"
    print(f"Using backend: {settings.llm_base_url}, API Key: {api_key}" )
    return AsyncOpenAI(

        base_url=settings.llm_base_url,
        api_key=api_key,
    )

class CPUOutput(BaseModel):
    cpu_percent: float
    high_usages: bool
    recommendation: str

@function_tool
def check_cpu():
    """
    Narzędzie do monitorowania obciążenia CPU.
    Zwraca aktualne obciążenie CPU w procentach.
    """
    import psutil
    cpu_load = psutil.cpu_percent(interval=1)
    return {
        "cpu_percent": cpu_load,
        "high_usages": cpu_load > 80,  # Przykładowy próg wysokiego obciążenia
        "recommendation": "Zaleca się zmniejszenie obciążenia CPU." if cpu_load > 80 else "Obciążenie CPU w normie."
    }

async def main():
    mcp_helper_server = MCPServerStreamableHttp(
        name="My MCP Server for Monitoring",
        params={"url": settings.mcp_url},   # http://mcp-server:8001/mcp
    )
    openai_client = build_openai_client()

   # 3. Definicja agenta
    async with mcp_helper_server, openai_client:
        cpu_agent = Agent(
            name="CPUAgent",
            instructions="""
            Sprawdź CPU narzędziem check_cpu.
            Zwróć odpowiedź w strukturze CPUOutput używając DOKŁADNIE wartości zwróconych przez narzędzie:
            - cpu_percent: wartość z narzędzia (może być 0.0 - to jest poprawny wynik)
            - high_usages: wartość z narzędzia
            - recommendation: wartość pola 'recommendation' zwróconą przez narzędzie - przepisz ją bez zmian
            """,

            model=OpenAIChatCompletionsModel(
                model=settings.model_name,      # openai/gpt
                openai_client=openai_client,
            ),
            output_type=CPUOutput,    # w jakim formacie zwracać odpowiedzi
            tools=[check_cpu],    # skąd brać narzędzia
        )


        agent = Agent(
            name="DevOpsAgent",
            instructions="Jesteś głównym agentem, jeśli pytają o obciążenie CPU, delegujesz zadanie do CPUAgenta.",
            model=OpenAIChatCompletionsModel(
                model=settings.model_name,      # openai/gpt
                openai_client=openai_client,
            ),
            handoffs=[
                cpu_agent   
            ],    # skąd brać narzędzia
            mcp_servers=[mcp_helper_server],    # skąd brać narzędzia
        )

        results = await Runner.run(
            agent, "Sprawdz obciazenie CPU.",
            runConfig={"max_iterations": 3}  # ograniczamy liczbę iteracji, aby uniknąć nieskończonych pętli
        )
        print("Final Results:", results.final_output)

if __name__ == "__main__":
    asyncio.run(main())