(* Upload directly to OpenPLC Runtime as a .st file.
   cmd    is at %QW100 = Modbus holding register 100: the pattern sent to the bridge.
   manual is at %QW101 = Modbus holding register 101: set by pattern_gui.py.
          1..5 = hold that pattern; 0 = automatic sequence.
   TCP 502 on the runtime's built-in server. *)

PROGRAM sequence
  VAR
    cmd AT %QW100 : INT;
    manual AT %QW101 : INT;
  END_VAR
  VAR
    t : TON;
    seq_step : INT;
  END_VAR

  (* Advance the step once per second, cycling 1..5.
     Starts at 0 (ignored by the bridge). *)
  t(IN := NOT t.Q, PT := T#1s);
  IF t.Q THEN
    IF seq_step >= 5 THEN
      seq_step := 1;
    ELSE
      seq_step := seq_step + 1;
    END_IF;
  END_IF;

  IF manual > 0 THEN
    cmd := manual;
  ELSE
    cmd := seq_step;
  END_IF;
END_PROGRAM

CONFIGURATION Config0
  RESOURCE Res0 ON PLC
    TASK task0(INTERVAL := T#20ms, PRIORITY := 0);
    PROGRAM instance0 WITH task0 : sequence;
  END_RESOURCE
END_CONFIGURATION
