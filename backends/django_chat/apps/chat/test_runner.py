
from django.test.runner import DiscoverRunner


class AIResponseTestRunner(DiscoverRunner):
    """
    Adds custom arguments to Django's test command.

    --start N:    Run test cases starting from N.
    --case N:     Run only test case N.
    --warmup:     Execute predefined warm-up prompts once.
    --repeat N:   Repeat each selected test case N times.
    """

    @staticmethod
    def add_arguments(parser):
        DiscoverRunner.add_arguments(parser)

        selection = parser.add_mutually_exclusive_group()

        selection.add_argument(
            "--start",
            type=int,
            default=1,
            metavar="N",
            help="Start AI response testing from case number N.",
        )

        selection.add_argument(
            "--case",
            type=int,
            default=None,
            metavar="N",
            help="Run only AI response test case number N.",
        )

        parser.add_argument(
            "--warmup",
            action="store_true",
            default=False,
            help="Execute predefined warm-up prompts once before actual tests.",
        )

        parser.add_argument(
            "--repeat",
            type=int,
            default=1,
            metavar="N",
            help="Number of times to execute each selected test case.",
        )

    def __init__(
        self,
        *args,
        start=1,
        case=None,
        warmup=False,
        repeat=1,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        if start < 1:
            raise ValueError("--start must be at least 1.")

        if case is not None and case < 1:
            raise ValueError("--case must be at least 1.")

        if repeat < 1:
            raise ValueError("--repeat must be at least 1.")

        self.ai_start_case = start
        self.ai_only_case = case
        self.ai_warmup_enabled = warmup
        self.ai_repeat_count = repeat

    def build_suite(self, *args, **kwargs):
        suite = super().build_suite(*args, **kwargs)

        def configure_tests(test_suite):
            for test in test_suite:
                if hasattr(test, "__iter__"):
                    configure_tests(test)
                else:
                    test.ai_start_case = self.ai_start_case
                    test.ai_only_case = self.ai_only_case
                    test.ai_warmup_enabled = self.ai_warmup_enabled
                    test.ai_repeat_count = self.ai_repeat_count

        configure_tests(suite)

        return suite
