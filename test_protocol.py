from pathlib import Path
import asyncio, os, tempfile, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
async def main():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp,'demo.txt').write_text('hello', encoding='utf-8')
        env=os.environ.copy(); env['WORKSPACE_ROOT']=tmp
        async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(Path('server.py').resolve())],env=env)) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                assert 'read_text' in [t.name for t in (await session.list_tools()).tools]
                result=await session.call_tool('read_text',{'relative':'demo.txt'})
                assert not result.isError and 'hello' in str(result.content)
                result=await session.call_tool('read_text',{'relative':'../outside.txt'})
                assert result.isError
                print('MCP protocol smoke test PASS')
asyncio.run(main())
