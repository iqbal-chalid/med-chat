from django.test.runner import DiscoverRunner


class AIResponseTestRunner(DiscoverRunner):
    """
    Adds --start and --case arguments to Django's test command.

    --start N: Run test cases starting from N.
    --case N:  Run only test case N.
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

    def __init__(self, *args, start=1, case=None, **kwargs):
        super().__init__(*args, **kwargs)

        if start < 1:
            raise ValueError("--start must be at least 1.")

        if case is not None and case < 1:
            raise ValueError("--case must be at least 1.")

        self.ai_start_case = start
        self.ai_only_case = case

    def build_suite(self, *args, **kwargs):
        suite = super().build_suite(*args, **kwargs)

        def configure_tests(test_suite):
            for test in test_suite:
                if hasattr(test, "__iter__"):
                    configure_tests(test)
                else:
                    test.ai_start_case = self.ai_start_case
                    test.ai_only_case = self.ai_only_case

        configure_tests(suite)

        return suite
