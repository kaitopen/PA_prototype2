PROGRAM sequence
  VAR
    t : TON;
    step : INT := 1;
  END_VAR

  (* Advance the step once per second, cycling 1..5. Value 0 is never sent. *)
  t(IN := NOT t.Q, PT := T#1s);
  IF t.Q THEN
    step := step + 1;
    IF step > 5 THEN
      step := 1;
    END_IF;
  END_IF;

  (* Holding register 0 in the OpenPLC Modbus slave view. *)
  %QW100 := step;
END_PROGRAM
