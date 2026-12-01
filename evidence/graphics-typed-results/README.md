# Saved results for 38 graphics requirements

The report binds selected returns and continuation markers from 18 Native cases and 76 conditions to the call sites in their inputs. A separate fixed input and a diagnostic at the target line establish rejection by public PyEmuera 3.0.0. The background cases record RESULT and continuation. They do not sample the RESULTS sentinel, dynamic helper side effects, or rendered pixels.

[Conditions, observations and evidence SHA-256 values](observations.json)

From the root of the extracted survey, verify the results against the included inputs and logs. The command runs offline without a Windows GUI session.

~~~text
python -I -B evidence/graphics-typed-results/verify.py SURVEY_ZIP --verify-published
~~~

## 44 additional requirements

The [additional case evidence](remaining-observations.json) records Native results and continuation and direct rejection by public 3.0.0 for 42 requirements. A missing-sprite input establishes that condition only. MOUSEX and MOUSEY retain the sampled coordinates for each run.

The two SPRITECREATED requirements retain separate cases for a return of 0 and continuation without resources, and for a Native return of 1 and a public 3.0.0 E_UNSUPPORTED diagnostic with an active resource declaration.

~~~text
python -I -B evidence/graphics-typed-results/verify.py SURVEY_ZIP --verify-remaining
~~~
