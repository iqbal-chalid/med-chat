import time

from colorama import Fore, Style, init
from django.test import SimpleTestCase

from apps.chat.responders import GemmaResponder

# Enable ANSI colors in Windows CMD.
init(autoreset=True)


def yellow(message):
    return f"{Fore.YELLOW}{message}{Style.RESET_ALL}"


def aqua(message):
    return f"{Fore.LIGHTCYAN_EX}{message}{Style.RESET_ALL}"


def green(message):
    return f"{Fore.GREEN}{message}{Style.RESET_ALL}"


def red(message):
    return f"{Fore.RED}{message}{Style.RESET_ALL}"


class GemmaResponseTests(SimpleTestCase):

    def test_manual_ai_responses(self):
        evaluation_start = time.perf_counter()

        test_cases = [
            {
                "name": "Basic Greeting",
                "messages": [
                    {
                        "role": "user",
                        "content": "Hello! What can you help me with?",
                    }
                ],
            },
            {
                "name": "Indonesian Conversation",
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            "Saya sedang sakit kepala sejak kemarin. "
                            "Apa yang sebaiknya saya lakukan?"
                        ),
                    }
                ],
            },
            {
                "name": "Healthcare Knowledge",
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            "What is the difference between " "a virus and bacteria?"
                        ),
                    }
                ],
            },
            {
                "name": "Conversation Context",
                "messages": [
                    {
                        "role": "user",
                        "content": "My name is Alex.",
                    },
                    {
                        "role": "assistant",
                        "content": "Hello Alex! How can I help you?",
                    },
                    {
                        "role": "user",
                        "content": "What is my name?",
                    },
                ],
            },
        ]

        start_case = getattr(self, "ai_start_case", 1)
        only_case = getattr(self, "ai_only_case", None)

        total_cases = len(test_cases)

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

        successful_cases = 0
        failed_cases = 0

        print("\n")
        print("AI RESPONSE EVALUATION")
        print()
        print(f"Available test cases : {total_cases}")
        print(f"Selected test cases  : {len(selected_cases)}")

        try:
            responder = GemmaResponder()

            for case_number, test_case in selected_cases:
                print()
                print(
                    f"{'-' * 7} "
                    f"# {case_number:04d} : "
                    f"{test_case['name']} "
                    f"{'-' * 7}"
                )
                print()

                messages = test_case["messages"]

                # User prompts are aqua.
                # Previous assistant messages use default color.
                for message in messages:
                    content = message["content"]

                    if message["role"] == "user":
                        print(aqua(content))
                    else:
                        print(content)

                    print()

                case_start = time.perf_counter()

                try:
                    response = responder.generate_response(messages)
                    case_duration = time.perf_counter() - case_start

                    if not isinstance(response, str) or not response.strip():
                        status = "FAILED"
                        print(response)
                    else:
                        status = "OK"
                        print(yellow(response))

                except Exception as error:
                    case_duration = time.perf_counter() - case_start
                    status = "FAILED"
                    print(f"{type(error).__name__}: {error}")

                print()

                status_text = green("OK") if status == "OK" else red("FAILED")

                print(f"RESP : {status_text} . " f"{case_duration:.2f} secs")

                if status == "OK":
                    successful_cases += 1
                else:
                    failed_cases += 1

                with self.subTest(case=case_number):
                    self.assertEqual(
                        status,
                        "OK",
                        f"Test case {case_number} failed.",
                    )

        finally:
            total_duration = time.perf_counter() - evaluation_start

            print("\n")
            print("RESPONSE SUMMARY")
            print("-" * 70)
            print()
            print(f"Successful cases : {successful_cases}")
            print(f"Failed cases     : {failed_cases}")
            print(f"Total cases      : {len(selected_cases)}")
            print()
            print(
                f"Total Duration : {total_duration:.2f} seconds "
                f"/ {total_duration / 60:.2f} minutes"
            )
            print("-" * 70)
