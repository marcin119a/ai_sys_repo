from fastmcp import FastMCP
from datetime import datetime

mcp = FastMCP("My MCP Server")
@mcp.tool
def status_systemu() -> dict:
    """Zwraca podstawowy status serwera"""
    import platform, shutil, psutil

    return {
    "system": platform.platform(), "cpu_percent": psutil.cpu_percent(interval=1), "ram_percent": psutil.virtual_memory().percent,
    "disk_percent": shutil.disk_usage("/").used / shutil.disk_usage("/").total * 100, "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8001)
