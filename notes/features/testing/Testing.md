# TODO - first iteration
- [ ] create given when then scenarios, start small -> 1 test: WHEN session is started THEN ids are recorded, etc
- [ ] centralise the test files
- [ ] do not touch the old tests
- [ ] do not touch production code

# TODO - future iterations
- [ ] create params to test against [haiku, sonnet-low, sonnet-medium]
- [ ] scripts over direct ai usage -> I shoule be able to run from the command line
- [ ] spike: can i run an agent with specific instructions and clear context from cmd line, like `claude --model sonnet --effort low --barebones(no useless context like project files)`
- [ ] spike: can I run test subjects in sandbox
- [ ] create the necessary note files

# Test structure
## Naming

```python
def G_initial_state_W_action_happens_T_assertion():
	# given
	model = "sonnet"
	effort = "low"
	prompt = "Hello!"
	// ..
	
	expected_output = create_from_given_data()
	
	# when
	run_command("claude_sonnet_low_")
	
	# then
	output = get_latest_entries_using_log_output.py_script()
	do_assertions(expected, output)
```
## Parameters to test against
agents
## Assertions
Assertions are done via the log_tail.py script -> write directly to the DB. Don't worry about mixing data. Data separation for the testing environment will be implemented in the future.  