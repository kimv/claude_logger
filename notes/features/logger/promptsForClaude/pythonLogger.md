---
status: done
feature: logger
type: prompt
description: The original prompt Kim handed Claude to build the python logger, kept as a record of what was asked for, headed by the parts since superseded.
---

**Partly superseded.** The daily `app_<ddMMMYY>.log` file, the `print(log_line)`
echo and the dashed banner above and below a title are all gone —
[[tableNotLogFile]] and [[logSpillsIntoContext]]. `default_log_file_name` is now
`default_db_file_name`. Everything else still holds, and some of it is recorded
nowhere else: `logs_root_path` and `default_log_tag` in `logger/logs.config`, the
`+++ ` and ` +++` subtitle affixes, the `ddMMMYY-hh:mm:ss:ms` time format, and
the `G_<premise>_W_<action>_T_<assert>` test naming. The two file-size limits it
also asked for — 150 lines for the logger, 100 for `time_utils.py` — are
superseded by [[codeStandards]], which counts code lines rather than raw ones
and treats the number as a prompt to check rather than a limit.

# Context
You will assist me ub updating a python logger script. Follow these steps: 
1. Analyze the script and the requirements for the other files. 
2. Ask me questions about any ambiguity regarding the task. 
3. Create a plan that I will review. 
4. After I approve the plan -> create a logger dir; this is where all files will live 
5. Make the updates to the script
6. Create the config, test and  time_utils file
7. Check the tests pass
Be concise in your responses. Leave out unnecessary fillers and sacrifice grammar for the sake of conciseness.
# The main script
class Logger:  
    def __init__(self, config: LogsConfig):  
        self.filename = config.file_name  
        self.default_tag = config.default_log_tag  
        self.time_utils = time_utils  
  
    def create_log_message(self, message, tag):  
        time = self.time_utils.current_time_pretty()  
        return "{}: {} -> {}".format(time, tag, message)  
  
    def log_current_time(self):  
        self.log(f"Current time = {self.time_utils.current_time_pretty()}")  
  
    def log(self, message, tag=None):  
        if tag is None:  
            tag = self.default_tag  
  
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)  
        f = open(self.filename, "a")  
        try:  
            log_line = self.create_log_message(message, tag)  
            print(log_line)  
            f.write(log_line + '\n')  
  
        finally:  
            f.close()

Adapt the following script with the following specs in a dir called logger:
- create LogsConfig here, in this script
- add optional title parameter to the `log` method -> if not null, it writes an empty line, followed by a lign of dashes exactly as long as the title, followed by the title on a new line, followed by another set of dashes that are as long as the title
- add optional subtitle parameter -> this must appear in the logs with the prefix "+++ " and the suffix " +++"; notice the spaces after the pluses in the prefix and before the pluses in the suffix; the subtitle can appear even if a title is missing 
- add the current date to the name of the logs file so a new file is generated each day; the format should be `ddMMMYY`
- the file must be under 150 lines

# Create a logs.config file with these values
- default_log_file_name
- logs_root_path
- it must sit in the logger dir

# Create the time_utils.py file
- the format for the pretty method should be: `ddMMMYY-hh:mm:ss:ms`
- add a pretty method for the date format needed for the file name
- the file must be under 100 lines
- it must sit in the logger dir

# Create the test file
- follow the given-when-then naming pattern, clearly stating each state with the following test name format: `G_<state_the_premise>_W_<state_the_action>_T_<assert>`
- the test implementation must clearly separate the given-when-then sections of the test:
	```python
def G_log_only_contains_message_W_log_is_called_T_the_message_was_written_to_a_file():
	# given
	logger = createTestLogger()
	message = "Some message"
	
	# when
	logger.log(message = message, title = null, subtitle = null)
	
	# then
	assertFileContainsTheMessage()
	```
- the test must write to an actual file and make any assertions against that file; the name of this file must be the name from the config file with the suffix "_test_<date_with_format=ddMMMYYhhmmss>"

