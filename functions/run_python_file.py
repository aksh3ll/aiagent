import os
from subprocess import run
from google.genai import types

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Return the result of the execution of the specified file relative to the working directory, with the arguments added to the command line",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="filename of the file we want to run, relative to the working directory (default is the working directory itself)",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="array of arguments we can add to the command line",
            ),
        },
        required=["file_path"],
    ),
)

def run_python_file(working_directory, file_path, args=None):
    try:
        working_dir_abs = os.path.abspath(working_directory) 
        absolute_file_path = os.path.normpath(os.path.join(working_dir_abs, file_path))

        if os.path.commonpath([working_dir_abs, absolute_file_path]) != working_dir_abs:
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        if not os.path.isfile(absolute_file_path):
            return f'Error: "{file_path}" does not exist or is not a regular file'
        if not file_path[-3:] == '.py':
            return f'Error: "{file_path}" is not a Python file'

        command = ["python", absolute_file_path]
        if args:
            command.extend(args)
        process = run(command, cwd=os.path.dirname(absolute_file_path), capture_output=True, timeout=30, text=True)

        result = []
        if process.returncode != 0:
             result.append(f'Process exited with code {process.returncode}')
        if not process.stdout and not process.stderr:
            result.append('No output produced')
        else:
            if process.stdout:
                result.append(f'STDOUT: {process.stdout}')
            if process.stderr:
                result.append(f'STDERR: {process.stderr}')
                
        return '\n'.join(result)

    except Exception as e:
        return f"Error: executing Python file: {e}"
