import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from tools import FUNCTION_NAME_TO_FUNCTION_MAP, TOOLS
from utilities.utils import log

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY"),
)

messages = [] 
MAX_STEPS = 5
MAX_TOOL_ROUNDS = 5
messages.append(
    {
        "role": "system",
        "content": (
            "Be concise and accurate. Whenever the user asks for the current time or date, "
            "call get_current_time with the clearest available location. Accept city, region, "
            "country, landmark, or valid IANA timezone names. Normalize vague names when "
            "reasonable, such as 'Seattle' for Seattle, 'NYC' as New York, or 'UK' as London, "
            "but do not invent a location if the user does not provide one. Never guess or "
            "invent a time; report only what the tool returns."
        ),
    }
)
#chained tool calling : 
for step in range(MAX_STEPS):
    user_input = input("\nYou:")

    if user_input.lower() in ["exit", "quit", "bye"]:
        print("Exiting...")
        break

    messages.append(
        {
            "role": "user",
            "content": user_input,
        }
    )
    tool_round = 0
    while True:
        response = client.chat.completions.create(
            model=os.getenv("MODEL"),
            messages=messages,
            tools=TOOLS,
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            break

        log(f"step {step+1}: model requested {len(msg.tool_calls)} tool calls")
        if tool_round >= MAX_TOOL_ROUNDS:
            break

        tool_round += 1
        messages.append(msg)

        for tool_call in msg.tool_calls:
            func_name = tool_call.function.name
            try:
               func_args = json.loads(tool_call.function.arguments or "{}")
               log(f"func_name is: {func_name} (func_args:{func_args})")
               fn = FUNCTION_NAME_TO_FUNCTION_MAP[func_name]
               result = fn(**func_args)
            except Exception as exc:
                result = f"Error: while running {func_name}: {exc}"
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result),
                    "name": func_name,
                }
            )
    if msg.tool_calls:
        fallback = "Sorry, I could not finish this within the tool-step limit."
        messages.append({
            "role": "assistant",
            "content": fallback,
        })
        print("Assistant: " + fallback)
        continue

    messages.append({
        "role": "assistant",
        "content": msg.content,
    })

    print("LLM response:" + msg.content or " ")

