import os
import argparse
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from system_prompt import system_prompt
from call_function import available_functions, call_function

load_dotenv()

api_key = os.environ.get("GEMINI_API_KEY")
if api_key is None:
    raise RuntimeError("GEMINI_API_KEY is required in your .env for this project to work")

client = genai.Client(api_key=api_key)

def call_gemini_client(client: genai.Client, query: str, verbose: bool = False):
    messages = [types.Content(role="user", parts=[types.Part(text=query)])]
    for _ in range(20):
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=messages,
            config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt),
        )

        if not response.usage_metadata:
            raise RuntimeError("Gemini call failed.\n", response)
        
        if response.candidates:
            for candidate in response.candidates:
                if candidate.content:
                    messages.append(candidate.content)
        
        function_responses = []
        if response.function_calls:
            for function_call in response.function_calls:
                function_call_result = call_function(function_call, verbose)
                if not function_call_result.parts:
                    raise RuntimeError(f"Error: Function call to {function_call.name} failed.\n", function_call_result)
                if function_call_result.parts[0].function_response is None:
                    raise RuntimeError(f"Error: Function call to {function_call.name} response is empty.\n", function_call_result)
                if not isinstance(function_call_result.parts[0].function_response, types.FunctionResponse):
                    raise RuntimeError(f"Error: Function call to {function_call.name} should be of type FunctionResponse.\n", function_call_result)
                if function_call_result.parts[0].function_response.response is None:
                    raise RuntimeError(f"Error: Function call to {function_call.name} response content is empty.\n", function_call_result)
                function_responses.append(function_call_result.parts[0])
                if verbose:
                    print(f"-> {function_call_result.parts[0].function_response.response}")
        else:
            print('Final response:\n', response.text)
            break  # No more function calls, exit the loop

        if function_responses:
            messages.append(types.Content(role="user", parts=function_responses))

        if verbose:
            # print(response)
            print(f'User prompt: {query}')
            print(f'Prompt tokens: {response.usage_metadata.prompt_token_count}')
            print(f'Response tokens: {response.usage_metadata.candidates_token_count}')
    else:
        sys.exit(1)  # Exit if max iterations reached without final response


def get_args_from_command_line():
    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument('-t', '--test', action='store_true')
    parser.add_argument('-v', '--verbose', action='store_true', help="Enable verbose output")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    return parser.parse_args()


def main():
    print("Hello from aiagent!")
    args = get_args_from_command_line()
    if args.test:
        call_gemini_client(client, "Why is Boot.dev such a great place to learn backend development? Use one paragraph maximum.", args.verbose)
    elif args.user_prompt:
        call_gemini_client(client, args.user_prompt, args.verbose)


if __name__ == "__main__":
    main()
