import re


def find_errors(testinfra_files):
    error_grep_pattern = r"^ERROR [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}T.*$"
    error_py_pattern = r"^ERROR \d{4}-\d{2}-\d{2}T.*$"
    error_found = False

    for log_file in testinfra_files:
        if log_file.path.endswith("solr.log") or not log_file.is_file:
            continue

        if log_file.contains(error_grep_pattern):
            error_found = True

            lines_of_log_file = log_file.content_string.splitlines()
            for i, line in enumerate(lines_of_log_file):
                match = re.search(error_py_pattern, line)
                if match:
                    # Print the error and the stack trace to provide more context
                    current_line = i + 1
                    print(f"{log_file.path}:{i} - {lines_of_log_file[i]}")
                    while len(lines_of_log_file) > current_line and not (
                        lines_of_log_file[current_line].startswith("ERROR ")
                        or lines_of_log_file[current_line].startswith("INFO ")
                        or lines_of_log_file[current_line].startswith("WARN ")
                    ):
                        print(
                            f"{log_file.path}:{current_line} - {lines_of_log_file[current_line]}"
                        )
                        current_line = current_line + 1

                    print()

    return error_found
