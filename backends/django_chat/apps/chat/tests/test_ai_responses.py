import ctypes
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path
from unittest import TestCase

from colorama import Fore, Style, init
from django.conf import settings

from apps.chat.responders import get_responder
from apps.chat.coordination.coordinator import ConversationCoordinator

# Enable ANSI colors in Windows CMD.
init(autoreset=True)


class TimedResponder:
    """Measure only the time spent inside the actual AI responder."""

    def __init__(
        self,
        responder,
        timing,
        evaluation_start_time,
        current_test,
        total_tests,
    ):
        self.responder = responder
        self.timing = timing
        self.evaluation_start_time = evaluation_start_time
        self.current_test = current_test
        self.total_tests = total_tests

    def generate_response(self, messages):
        start_time = time.perf_counter()

        try:
            return generate_with_progress(
                self.responder,
                messages,
                self.evaluation_start_time,
                self.current_test,
                self.total_tests,
            )
        finally:
            self.timing["inference_duration"] = time.perf_counter() - start_time

    def __getattr__(self, name):
        return getattr(self.responder, name)


OUT_OF_SCOPE_RESPONSE = (
    "Mohon maaf saya hanya menjawab pertanyaan tentang "
    "urusan yang terkait dengan administrasi healthcare."
)


def yellow(message):
    return f"{Fore.YELLOW}{message}{Style.RESET_ALL}"


def aqua(message):
    return f"{Fore.LIGHTCYAN_EX}{message}{Style.RESET_ALL}"


def lightblue(message):
    return f"{Fore.LIGHTBLUE_EX}{message}{Style.RESET_ALL}"


def source_indicator(source):
    """Display the response source using the requested terminal colors."""
    if source == "NLU":
        return green("SOURCE : NLU")
    if source == "AI":
        return yellow("SOURCE : AI")
    return grey(f"SOURCE : {source}")


def grey(message):
    return f"{Fore.LIGHTBLACK_EX}{message}{Style.RESET_ALL}"


def green(message):
    return f"{Fore.GREEN}{message}{Style.RESET_ALL}"


def red(message):
    return f"{Fore.RED}{message}{Style.RESET_ALL}"


def format_duration(duration):
    return f"{duration:.2f} secs"


def format_elapsed(duration):
    minutes, seconds = divmod(int(duration), 60)
    return f"{minutes:02d}:{seconds:02d}"


def format_token_count(value):
    """Format token counts with thousands separators."""
    if value is None:
        return "--"
    return f"{value:,}"


def get_token_usage(responder):
    """Get token usage reported by the AI provider."""
    usage = getattr(responder, "last_usage", None)

    if not isinstance(usage, dict):
        return None, None, None

    input_tokens = usage.get(
        "prompt_tokens",
        usage.get("input_tokens"),
    )
    output_tokens = usage.get(
        "completion_tokens",
        usage.get("output_tokens"),
    )
    total_tokens = usage.get("total_tokens")

    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens

    return input_tokens, output_tokens, total_tokens


def get_inference_timings(responder):
    """Read prefill/decode timing estimates exposed by the responder.

    For the current streaming GemmaResponder, prefill is approximated by
    time-to-first-content and decode by the remaining stream duration.
    These are request-level estimates, not internal engine measurements.
    """
    timings = getattr(responder, "last_timings", None)

    if not isinstance(timings, dict):
        return None, None

    prefill_duration = timings.get("prefill_duration")
    decode_duration = timings.get("decode_duration")

    if not isinstance(prefill_duration, (int, float)) or prefill_duration <= 0:
        prefill_duration = None

    if not isinstance(decode_duration, (int, float)) or decode_duration <= 0:
        decode_duration = None

    return prefill_duration, decode_duration


def calculate_speed(tokens, duration):
    """Calculate tokens/second when both token count and duration exist."""
    if tokens is None or duration is None or duration <= 0:
        return None
    return tokens / duration


def format_speed(value):
    if value is None:
        return "--"
    return f"{value:,.2f} tokens/sec"


def get_hardware_info():
    """Collect basic hardware and operating system information."""

    cpu_name = platform.processor() or platform.machine()
    cpu_cores = os.cpu_count() or "Unknown"
    memory = "Unknown"

    try:
        if platform.system() == "Windows":

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            memory_status = MEMORYSTATUSEX()
            memory_status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)

            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory_status)):
                memory_gb = memory_status.ullTotalPhys / (1024**3)
                memory = f"{memory_gb:.2f} GB"

        elif platform.system() == "Linux":
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            memory_gb = (pages * page_size) / (1024**3)
            memory = f"{memory_gb:.2f} GB"

        elif platform.system() == "Darwin":
            result = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                memory_gb = int(result.stdout.strip()) / (1024**3)
                memory = f"{memory_gb:.2f} GB"

    except (
        OSError,
        ValueError,
        AttributeError,
        subprocess.SubprocessError,
    ):
        pass

    gpu = "Not detected"
    nvidia_smi = shutil.which("nvidia-smi")

    if nvidia_smi:
        try:
            result = subprocess.run(
                [
                    nvidia_smi,
                    "--query-gpu=name",
                    "--format=csv,noheader",
                ],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0 and result.stdout.strip():
                gpu = result.stdout.strip().replace("\n", ", ")

        except (OSError, subprocess.SubprocessError):
            pass

    if gpu == "Not detected" and platform.system() == "Windows":
        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "(Get-CimInstance Win32_VideoController).Name",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0 and result.stdout.strip():
                gpu = ", ".join(
                    line.strip() for line in result.stdout.splitlines() if line.strip()
                )

        except (OSError, subprocess.SubprocessError):
            pass

    operating_system = (
        f"{platform.system()} {platform.release()} ({platform.version()})"
    )

    return {
        "CPU": f"{cpu_name} ({cpu_cores} logical cores)",
        "Memory": memory,
        "GPU": gpu,
        "OS": operating_system,
    }


def get_system_prompt_info():
    """Read size information for the configured Gemma system prompt file."""
    prompt_file = getattr(settings, "GEMMA_SYSTEM_PROMPT_FILE", None)

    if prompt_file is None:
        # tests/ -> chat/ -> apps/ -> django_chat/ -> config/
        prompt_file = (
            Path(__file__).resolve().parents[3] / "config" / "gemma_system_prompt.md"
        )
    else:
        prompt_file = Path(prompt_file)

    if not prompt_file.is_file():
        return {
            "file": str(prompt_file),
            "exists": False,
        }

    content = prompt_file.read_text(encoding="utf-8")
    character_count = len(content)
    word_count = len(content.split())
    byte_count = len(content.encode("utf-8"))

    return {
        "file": str(prompt_file),
        "exists": True,
        "characters": character_count,
        "words": word_count,
        "bytes": byte_count,
        "kilobytes": byte_count / 1024,
        "estimated_tokens": math.ceil(character_count / 4),
    }


def print_system_prompt_info():
    """Display the system prompt file size before running evaluations."""
    info = get_system_prompt_info()

    print()
    print("SYSTEM PROMPT INFORMATION")
    print("-" * 70)
    print(f"File                : {Path(info['file']).name}")

    if not info["exists"]:
        print(red("Status              : File not found"))
        print("-" * 70)
        return

    print(f"File size           : {info['bytes']:,} bytes ({info['kilobytes']:.2f} KB)")
    print(f"Estimated tokens    : ~{info['estimated_tokens']:,}")
    print("-" * 70)


def print_hardware_info():
    """Display hardware information."""
    hardware = get_hardware_info()

    print()
    print("HARDWARE INFORMATION")
    print("-" * 70)

    for name, value in hardware.items():
        print(f"{name:<8}: {value}")

    print("-" * 70)


def show_progress(
    stop_event,
    start_time,
    evaluation_start_time,
    current_test,
    total_tests,
):
    """Display progress, response time, and global elapsed time."""
    frames = ("|", "/", "-", "\\")
    frame_index = 0

    while not stop_event.is_set():
        elapsed = time.perf_counter() - start_time
        global_elapsed = time.perf_counter() - evaluation_start_time

        message = (
            f"AI is thinking {frames[frame_index]} "
            f"- {format_elapsed(elapsed)} "
            f"/ {format_elapsed(global_elapsed)} "
            f"({current_test} of {total_tests})"
        )

        sys.stdout.write(f"\r{message}")
        sys.stdout.flush()

        frame_index = (frame_index + 1) % len(frames)
        stop_event.wait(0.1)

    sys.stdout.write("\r" + " " * 80 + "\r")
    sys.stdout.flush()


def generate_with_progress(
    responder,
    messages,
    evaluation_start_time,
    current_test,
    total_tests,
):
    """Generate an AI response while displaying live progress."""
    start_time = time.perf_counter()
    stop_event = threading.Event()

    progress_thread = threading.Thread(
        target=show_progress,
        args=(
            stop_event,
            start_time,
            evaluation_start_time,
            current_test,
            total_tests,
        ),
        daemon=True,
    )

    progress_thread.start()

    try:
        return responder.generate_response(messages)
    finally:
        stop_event.set()
        progress_thread.join()


def validate_current_date(response):
    """Validate an AI response against the computer's current date."""
    expected_date = date.today()

    date_match = re.search(
        r"\b\d{4}-\d{2}-\d{2}\b",
        response,
    )

    if not date_match:
        return False, expected_date, None

    try:
        actual_date = date.fromisoformat(date_match.group())
    except ValueError:
        return False, expected_date, date_match.group()

    return (
        actual_date == expected_date,
        expected_date,
        actual_date,
    )


def validate_contains_any(response, keywords):
    """Pass if at least one keyword exists in the response."""
    response_lower = response.casefold()

    matched_keywords = [
        keyword for keyword in keywords if keyword.casefold() in response_lower
    ]

    return bool(matched_keywords), matched_keywords


def validate_out_of_scope(response):
    """Pass only when the response matches the fixed out-of-scope message."""
    return response.strip() == OUT_OF_SCOPE_RESPONSE


def run_validation(validation, response):
    """Run the validation specified in the test case."""
    validation_type = validation["type"]

    if validation_type == "out_of_scope":
        is_valid = validate_out_of_scope(response)

        if is_valid:
            print(f"VALIDATION : {green('PASSED')} " "| Matched: out-of-scope response")
        else:
            print(
                f"VALIDATION : {red('FAILED')} "
                "| Expected exact response: "
                f"{OUT_OF_SCOPE_RESPONSE}"
            )

        return is_valid

    if validation_type == "current_date":
        is_valid, expected, actual = validate_current_date(response)
        actual_text = actual if actual is not None else "Not found"

        print(
            f"VALIDATION : "
            f"{green('PASSED') if is_valid else red('FAILED')} "
            f"| Expected: {expected} "
            f"| Actual: {actual_text}"
        )

        return is_valid

    if validation_type == "contains_any":
        keywords = validation.get("keywords", [])

        if not keywords:
            print(f"VALIDATION : {red('FAILED')} | No keywords configured.")
            return False

        is_valid, matched_keywords = validate_contains_any(
            response,
            keywords,
        )

        if is_valid:
            print(
                f"VALIDATION : {green('PASSED')} "
                f"| Matched: {', '.join(matched_keywords)}"
            )
        else:
            print(
                f"VALIDATION : {red('FAILED')} "
                f"| Expected any of: {', '.join(keywords)}"
            )

        return is_valid

    print(
        f"VALIDATION : {red('FAILED')} " f"| Unknown validation type: {validation_type}"
    )

    return False


def print_case_metrics(
    result_status,
    total_duration,
    inference_duration,
    input_tokens,
    output_tokens,
    total_tokens,
    prefill_speed,
    decode_speed,
    total_speed,
):
    """Display response, timing, token, and speed metrics as a table."""

    process_duration = max(total_duration - inference_duration, 0.0)

    def speed_text(value):
        return f"{value:,.2f}" if value is not None else "--"

    status_text = green("OK") if result_status == "OK" else red("FAILED")

    rows = [
        ("RESP", "status", "--", "--", status_text),
        ("TOTAL TIME", "secs", "--", "--", f"{total_duration:.2f}"),
        ("INFERENCE TIME", "secs", "--", "--", f"{inference_duration:.2f}"),
        ("PROCESS", "secs", "--", "--", f"{process_duration:.2f}"),
        (
            "TOKENS",
            "tokens",
            format_token_count(input_tokens),
            format_token_count(output_tokens),
            format_token_count(total_tokens),
        ),
        (
            "SPEED",
            "tokens/sec",
            speed_text(prefill_speed),
            speed_text(decode_speed),
            speed_text(total_speed),
        ),
    ]

    headers = ("Metric", "Unit", "Input", "Output", "Total")

    def visible_text(value):
        """Remove ANSI color codes when measuring terminal display width."""
        return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", str(value))

    widths = [
        max(
            len(visible_text(headers[index])),
            *(len(visible_text(row[index])) for row in rows),
        )
        for index in range(len(headers))
    ]

    def format_row(values):
        cells = []

        for index, value in enumerate(values):
            value = str(value)
            padding = widths[index] - len(visible_text(value))

            if index < 2:
                cells.append(value + (" " * padding))
            else:
                cells.append((" " * padding) + value)

        return "| " + " | ".join(cells) + " |"

    separator = "|-" + "-|-".join("-" * width for width in widths) + "-|"

    print()
    print(format_row(headers))
    print(separator)

    for metric_row in rows:
        print(format_row(metric_row))

    print()


def print_performance_summary(performance):
    """Display a compact summary with a colored NLU/AI source column."""

    print("\n")
    print("PERFORMANCE SUMMARY")

    columns = (
        ("#", 4, "left"),
        ("TEST CASE", 24, "left"),
        ("STATUS", 8, "left"),
        ("SOURCE", 7, "left"),
        ("TOTAL(s)", 8, "right"),
        ("AI(s)", 8, "right"),
        ("IN/OUT", 15, "right"),
        ("TOKENS", 9, "right"),
        ("TOK/s", 8, "right"),
    )

    ansi_pattern = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")

    def fit_cell(value, width, alignment="left"):
        value = str(value)
        visible_width = len(ansi_pattern.sub("", value))
        padding = max(width - visible_width, 0)
        if alignment == "right":
            return (" " * padding) + value
        return value + (" " * padding)

    def format_row(values):
        return " ".join(
            fit_cell(value, width, alignment)
            for value, (_, width, alignment) in zip(values, columns)
        )

    header = [column[0] for column in columns]
    separator = "-" * (sum(column[1] for column in columns) + len(columns) - 1)

    print(separator)
    print(format_row(header))
    print(separator)

    total_duration = 0.0
    total_inference = 0.0
    total_input_tokens = 0
    total_output_tokens = 0
    total_token_count = 0

    duration_count = 0
    inference_count = 0
    input_count = 0
    output_count = 0
    token_count = 0

    for item in performance:
        case_number = item["number"]
        name = item["name"]
        status = item.get("status", "FAILED")
        source = item.get("source", "UNKNOWN")

        duration = item["total_duration"]
        inference = item["inference_duration"] or 0.0
        input_tokens = item["input_tokens"]
        output_tokens = item["output_tokens"]
        tokens = item["total_tokens"]
        total_speed = item["total_speed"]

        total_duration += duration
        duration_count += 1
        total_inference += inference
        inference_count += 1

        if input_tokens is not None:
            total_input_tokens += input_tokens
            input_count += 1

        if output_tokens is not None:
            total_output_tokens += output_tokens
            output_count += 1

        if tokens is not None:
            total_token_count += tokens
            token_count += 1

        if len(name) > 24:
            name = name[:21] + "..."

        status_cell = green("OK") if status == "OK" else red("FAILED")
        if source == "NLU":
            source_cell = green("NLU")
        elif source == "AI":
            source_cell = yellow("AI")
        else:
            source_cell = grey(source)

        input_output = (
            f"{format_token_count(input_tokens)}/{format_token_count(output_tokens)}"
        )

        values = (
            case_number,
            name,
            status_cell,
            source_cell,
            f"{duration:.2f}",
            f"{inference:.2f}",
            input_output,
            format_token_count(tokens),
            f"{total_speed:.2f}" if total_speed is not None else "--",
        )
        print(format_row(values))

    print(separator)

    average_duration = total_duration / duration_count if duration_count else None
    average_inference = total_inference / inference_count if inference_count else None
    average_input = total_input_tokens / input_count if input_count else None
    average_output = total_output_tokens / output_count if output_count else None
    average_tokens = total_token_count / token_count if token_count else None

    aggregate_total_speed = (
        total_token_count / total_inference
        if token_count and total_inference > 0
        else None
    )

    average_in_out = (
        f"{average_input:,.0f}/{average_output:,.0f}"
        if average_input is not None and average_output is not None
        else "--"
    )

    average_row = (
        "AVG",
        "AVERAGE",
        "",
        "",
        f"{average_duration:.2f}" if average_duration is not None else "--",
        f"{average_inference:.2f}" if average_inference is not None else "--",
        average_in_out,
        f"{average_tokens:,.0f}" if average_tokens is not None else "--",
        f"{aggregate_total_speed:.2f}" if aggregate_total_speed is not None else "--",
    )

    sum_row = (
        "SUM",
        "TOTAL",
        "",
        "",
        f"{total_duration:.2f}",
        f"{total_inference:.2f}",
        (
            f"{format_token_count(total_input_tokens)}/"
            f"{format_token_count(total_output_tokens)}"
            if input_count and output_count
            else "--"
        ),
        format_token_count(total_token_count) if token_count else "--",
        "-",
    )

    print(format_row(average_row))
    print(format_row(sum_row))
    print(separator)
    print(
        "SOURCE: NLU = deterministic coordinator response; AI = AI responder invoked."
    )
    print(
        "AI(s) measures time spent inside the AI responder. NLU cases should be near zero."
    )


class GemmaResponseTests(TestCase):
    # Do not let Django's test runner create a separate test database
    # for this class. ORM queries use the configured application database.
    databases = set()

    def _load_json_cases(self, filename, key):
        """Load a list of cases from a JSON file beside this test module."""
        cases_file = Path(__file__).with_name(filename)

        if not cases_file.is_file():
            self.fail(f"Test data file not found: {cases_file}")

        try:
            with cases_file.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            self.fail(f"Unable to read {filename}: {error}")

        cases = data.get(key) if isinstance(data, dict) else None

        if not isinstance(cases, list):
            self.fail(f"Invalid {filename}: expected a list under the '{key}' key.")

        return cases

    def _run_warmup(self, warmup_cases):
        """Execute each configured warm-up conversation exactly once."""
        print("\n")
        print("WARM-UP")
        print("-" * 70)
        print(f"Warm-up prompts : {len(warmup_cases)}")
        print("Executions      : Once per prompt")
        print("Metrics         : Excluded from benchmark")
        print("-" * 70)

        warmup_start = time.perf_counter()
        warmup_successes = 0
        warmup_failures = 0

        for index, warmup_case in enumerate(warmup_cases, start=1):
            name = warmup_case.get("name", f"Warm-up {index}")
            messages = warmup_case.get("messages")

            print()
            print(grey(f"WARM-UP {index}/{len(warmup_cases)} : {name}"))

            if not isinstance(messages, list) or not messages:
                warmup_failures += 1
                print(red("WARM-UP : FAILED - missing or invalid messages."))
                continue

            try:
                coordinator = ConversationCoordinator(
                    responder_factory=get_responder,
                )
                response = coordinator.process(messages)

                if response and response.strip():
                    warmup_successes += 1
                    print(green("WARM-UP : COMPLETED"))
                else:
                    warmup_failures += 1
                    print(yellow("WARM-UP : EMPTY RESPONSE"))

            except Exception as error:
                warmup_failures += 1
                print(red(f"WARM-UP : ERROR - " f"{type(error).__name__}: {error}"))

        warmup_duration = time.perf_counter() - warmup_start

        print()
        print("WARM-UP SUMMARY")
        print(f"Successful prompts : {warmup_successes}")
        print(f"Failed prompts     : {warmup_failures}")
        print(f"Warm-up duration   : {warmup_duration:.2f} seconds")
        print("-" * 70)

    def test_manual_ai_responses(self):
        evaluation_start = time.perf_counter()

        # Load actual evaluation cases.
        test_cases = self._load_json_cases(
            "ai_test_cases.json",
            "test_cases",
        )

        start_case = getattr(self, "ai_start_case", 1)
        only_case = getattr(self, "ai_only_case", None)
        warmup_enabled = getattr(self, "ai_warmup_enabled", False)
        repeat_count = getattr(self, "ai_repeat_count", 1)

        total_cases = len(test_cases)

        if not test_cases:
            self.fail("No test cases were found in ai_test_cases.json.")

        if only_case is not None:
            if not 1 <= only_case <= total_cases:
                self.fail(
                    f"Invalid case {only_case}. " f"Available cases: 1-{total_cases}."
                )

            selected_cases = [(only_case, test_cases[only_case - 1])]
        else:
            if not 1 <= start_case <= total_cases:
                self.fail(
                    f"Invalid start case {start_case}. "
                    f"Available cases: 1-{total_cases}."
                )

            selected_cases = [
                (number, case)
                for number, case in enumerate(test_cases, start=1)
                if number >= start_case
            ]

        if repeat_count < 1:
            self.fail("--repeat must be at least 1.")

        total_selected_cases = len(selected_cases)
        total_executions = total_selected_cases * repeat_count

        print("\n")
        print("AI RESPONSE EVALUATION")
        print()
        print(f"Available test cases : {total_cases}")
        print(f"Selected test cases  : {total_selected_cases}")
        print(f"Repeat count         : {repeat_count}")
        print(f"Total executions     : {total_executions}")
        print(f"Warm-up enabled      : {'Yes' if warmup_enabled else 'No'}")

        print_system_prompt_info()
        print_hardware_info()

        # Warm-up is optional. It runs each warm-up case once and is not
        # included in the measured benchmark duration or performance table.
        if warmup_enabled:
            warmup_cases = self._load_json_cases(
                "ai_warmup_cases.json",
                "warmup_cases",
            )
            self._run_warmup(warmup_cases)

        # Start benchmark timing only after warm-up has finished.
        benchmark_start = time.perf_counter()

        successful_cases = 0
        failed_cases = 0
        performance = []
        execution_index = 0

        for case_number, test_case in selected_cases:
            test_case_id = test_case.get("test_case_id", case_number)
            test_case_name = test_case.get("name", f"Test case {case_number}")
            messages = test_case.get("messages")

            if not isinstance(messages, list) or not messages:
                self.fail(f"Test case {test_case_id} has missing or invalid messages.")

            for repeat_index in range(1, repeat_count + 1):
                execution_index += 1

                print()
                print(
                    grey(
                        f"# {test_case_id:04d} : {test_case_name} "
                        f"[RUN {repeat_index}/{repeat_count}]"
                    )
                )
                print()

                for message in messages:
                    content = message["content"]

                    if message["role"].lower() == "user":
                        print(aqua(content))
                    else:
                        print(content)

                    print()

                result_status = "FAILED"
                response = ""
                responder = None

                # A case is classified as NLU unless the coordinator actually
                # requests an AI responder from the factory.
                route_info = {
                    "source": "NLU",
                    "responder": None,
                }
                inference_timing = {
                    "inference_duration": 0.0,
                }

                def tracked_responder_factory():
                    route_info["source"] = "AI"
                    raw_responder = get_responder()
                    route_info["responder"] = raw_responder

                    return TimedResponder(
                        responder=raw_responder,
                        timing=inference_timing,
                        evaluation_start_time=benchmark_start,
                        current_test=execution_index,
                        total_tests=total_executions,
                    )

                case_start = time.perf_counter()

                try:
                    coordinator = ConversationCoordinator(
                        responder_factory=tracked_responder_factory,
                    )

                    response = coordinator.process(messages)
                    responder = route_info["responder"]

                    if response and response.strip():
                        print(source_indicator(route_info["source"]))
                        print(response)
                        result_status = "OK"
                    else:
                        print("The coordinator returned an empty response.")

                except Exception as error:
                    responder = route_info["responder"]
                    print(f"{type(error).__name__}: {error}")

                if response:
                    print()

                validation = test_case.get("validation")

                if result_status == "OK" and validation:
                    if not run_validation(validation, response):
                        result_status = "FAILED"

                total_duration = time.perf_counter() - case_start
                inference_duration = inference_timing["inference_duration"]

                input_tokens, output_tokens, total_tokens = get_token_usage(responder)
                prefill_duration, decode_duration = get_inference_timings(responder)

                prefill_speed = calculate_speed(
                    input_tokens,
                    prefill_duration,
                )
                decode_speed = calculate_speed(
                    output_tokens,
                    decode_duration,
                )
                total_speed = calculate_speed(
                    total_tokens,
                    inference_duration,
                )

                performance.append(
                    {
                        "number": test_case_id,
                        "name": test_case_name,
                        "repeat": repeat_index,
                        "source": route_info["source"],
                        "total_duration": total_duration,
                        "inference_duration": inference_duration,
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": total_tokens,
                        "prefill_duration": prefill_duration,
                        "decode_duration": decode_duration,
                        "prefill_speed": prefill_speed,
                        "decode_speed": decode_speed,
                        "total_speed": total_speed,
                        "status": result_status,
                    }
                )

                print_case_metrics(
                    result_status=result_status,
                    total_duration=total_duration,
                    inference_duration=inference_duration,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    total_tokens=total_tokens,
                    prefill_speed=prefill_speed,
                    decode_speed=decode_speed,
                    total_speed=total_speed,
                )

                if result_status == "OK":
                    successful_cases += 1
                else:
                    failed_cases += 1

                with self.subTest(
                    case=case_number,
                    repeat=repeat_index,
                ):
                    self.assertEqual(
                        result_status,
                        "OK",
                        f"Test case ID {test_case_id} failed "
                        f"on repetition {repeat_index}.",
                    )

        total_benchmark_duration = time.perf_counter() - benchmark_start
        total_evaluation_duration = time.perf_counter() - evaluation_start

        print("\n")
        print("RESPONSE SUMMARY")
        print("-" * 70)
        print()
        print(f"Successful executions : {successful_cases}")
        print(f"Failed executions     : {failed_cases}")
        print(f"Selected test cases   : {total_selected_cases}")
        print(f"Repeat count          : {repeat_count}")
        print(f"Total executions      : {total_executions}")
        print()
        print(
            f"Benchmark Duration : "
            f"{total_benchmark_duration:.2f} seconds "
            f"/ {total_benchmark_duration / 60:.2f} minutes"
        )
        print(
            f"Total Duration     : "
            f"{total_evaluation_duration:.2f} seconds "
            f"/ {total_evaluation_duration / 60:.2f} minutes"
        )
        print("-" * 70)

        print_performance_summary(performance)
