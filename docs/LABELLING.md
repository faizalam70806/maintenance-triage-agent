# How to fill in the test requests

The test requests show how good the rules and the AI are on requests they have never seen. That only works if you follow three rules:

1. **Write the requests yourself**, the way technicians type on a phone: short, with spelling mistakes, no full sentences. Do not copy the development requests.
2. **Do not look at `triage_agent/vocabulary.py`** or at the AI prompt while you write. Otherwise you will use, or avoid, words that the rules know.
3. **Commit the file before you run `score`.** After that, nobody changes the rules, the prompt or the labels. If you find a wrong label later, say so in the README.

Write at least 30 requests, half English and half Hinglish. A useful mix is about 18 `new`, 5 `link` and 7 `ask`, with 4 to 6 safety requests in between.

## The file

Open `data/test_requests.csv` in a spreadsheet or a text editor. Replace the three `EXAMPLE` rows. Rows whose id starts with `EXAMPLE` are never scored. Save it as CSV (UTF-8), with commas.

| Column | What to write |
|---|---|
| `request_id` | `T01`, `T02` and so on |
| `language` | `english` or `hinglish` |
| `text` | The request. In a text editor, put it in double quotes if it has a comma |
| `action` | `new`, `link` or `ask` |
| `asset` | Asset code, for `new` and `link` |
| `job_type`, `trade`, `service_level`, `parts` | Only for `new` |
| `work_order` | Only for `link` |
| `safety` | `yes` or `no`, always |

`python3 -m triage_agent score` first checks the labels. If a code does not exist, or a job type is not allowed for the asset, it lists the mistakes and stops.

## Which action

- `link`: an open work order of the same asset already covers the same problem.
- `ask`: a careful person could not tell which asset is meant, or what is wrong with it. "Forklift not starting" is `ask`, because there are two forklifts.
- `new`: everything else.

One request should report one problem. If you write two problems in one request, label the more urgent one.

## Job type

Take the job types of the asset's type. **If two of them fit, take the one that is higher in this list.** If none of them fits, change the request.

| Job type | Use it when |
|---|---|
| `LEAK` | Water, oil, air, steam or gas is leaking, or there is a smell of gas. |
| `BELT` | The belt is torn, slipping, loose or off its track. |
| `BREAKDOWN` | The asset does not start, has stopped or keeps tripping. Trade: MECH if a mechanical cause is named, such as jammed, stuck, punctured or broken, otherwise ELEC. |
| `LOW-OUTPUT` | The asset runs but is too weak: low pressure, flow, speed, heating or cooling. |
| `ADJUST` | The asset runs but gives a wrong reading or a bad product. Trade: INST for a sensor, gauge or display, otherwise MECH. |
| `NOISE` | The asset runs with strange noise, vibration or too much heat. |
| `ELEC-PART` | An electrical part is faulty, burnt, smoking or sparking, or gives a shock, but the request does not say that the asset has stopped. |
| `MECH-PART` | A mechanical part is worn, loose, broken or missing, but the request does not say that the asset has stopped. |
| `SERVICE` | Planned work with no fault: oil or filter change, greasing or cleaning. |
| `INSPECT` | A routine check is asked for and no fault is named. |

Allowed job types and trades (`ELEC` electrical, `MECH` mechanical, `HVAC` cooling, `INST` instruments):

| Asset type | Job type and trade |
|---|---|
| `PUMP` | `LEAK` MECH, `BREAKDOWN` ELEC or MECH, `LOW-OUTPUT` MECH, `NOISE` MECH, `ELEC-PART` ELEC, `MECH-PART` MECH, `SERVICE` MECH, `INSPECT` MECH |
| `CONVEYOR` | `BELT` MECH, `BREAKDOWN` ELEC or MECH, `LOW-OUTPUT` MECH, `NOISE` MECH, `ELEC-PART` ELEC, `MECH-PART` MECH, `SERVICE` MECH, `INSPECT` MECH |
| `COMPRESSOR` | `LEAK` MECH, `BELT` MECH, `BREAKDOWN` ELEC or MECH, `LOW-OUTPUT` MECH, `ADJUST` INST, `NOISE` MECH, `ELEC-PART` ELEC, `SERVICE` MECH, `INSPECT` MECH |
| `FORKLIFT` | `LEAK` MECH, `BREAKDOWN` ELEC or MECH, `LOW-OUTPUT` MECH, `NOISE` MECH, `ELEC-PART` ELEC, `MECH-PART` MECH, `SERVICE` MECH, `INSPECT` MECH |
| `AIRCON` | `LEAK` HVAC, `BREAKDOWN` ELEC, `LOW-OUTPUT` HVAC, `NOISE` HVAC, `ELEC-PART` ELEC, `SERVICE` HVAC, `INSPECT` HVAC |
| `PANEL` | `BREAKDOWN` ELEC, `ELEC-PART` ELEC, `SERVICE` ELEC, `INSPECT` ELEC |
| `PACKER` | `BREAKDOWN` ELEC or MECH, `LOW-OUTPUT` MECH, `ADJUST` INST or MECH, `NOISE` MECH, `ELEC-PART` ELEC, `MECH-PART` MECH, `SERVICE` MECH, `INSPECT` MECH |
| `BOILER` | `LEAK` MECH, `BREAKDOWN` ELEC or MECH, `LOW-OUTPUT` MECH, `ADJUST` INST, `ELEC-PART` ELEC, `MECH-PART` MECH, `SERVICE` MECH, `INSPECT` MECH |

## Service level

| Level | When |
|---|---|
| 1 | A safety problem, or an asset of High criticality has stopped |
| 2 | Any other asset has stopped, or an asset of High criticality runs with a fault |
| 3 | Any other asset runs with a fault |
| 4 | `SERVICE` or `INSPECT`, no fault |

An asset has stopped only if the request says so, or says that it does not start or keeps tripping. Words such as "urgent" or "no hurry" do not change the level.

## Parts

List a part only if the request names it as broken, worn, leaking, empty, missing or to be replaced. A guess such as "bearing maybe" does not count. Write `code:quantity`, with `;` between two parts: `SP-3002:1;SP-3003:1`. Use the quantity in the request, or 1 if it gives none. Leave the column empty for no parts.

## Safety

Write `yes` if the request reports one of these five, in any words:

- fire, and also sparks
- smoke, and also a burning smell
- an electric shock
- a gas leak or a smell of gas, for any gas
- an injury

A safety request with the action `new` always has service level 1. A safety request can also be `ask`, if the asset is unclear.

## Codes

| Asset | Name | Type | Location | Criticality |
|---|---|---|---|---|
| `PU-101` | Cooling Water Pump | `PUMP` | Plant 1 / Utility Room | High |
| `PU-102` | Cooling Water Pump | `PUMP` | Plant 2 / Utility Room | Medium |
| `PU-103` | Effluent Pump | `PUMP` | Plant 1 / ETP | Medium |
| `CV-201` | Infeed Conveyor | `CONVEYOR` | Packing Hall / Line 1 | High |
| `CV-202` | Infeed Conveyor | `CONVEYOR` | Packing Hall / Line 2 | Medium |
| `CV-203` | Dispatch Conveyor | `CONVEYOR` | Warehouse / Dispatch Bay | Low |
| `CP-301` | Air Compressor | `COMPRESSOR` | Plant 1 / Compressor Room | High |
| `CP-302` | Air Compressor | `COMPRESSOR` | Plant 2 / Compressor Room | Medium |
| `FL-401` | Forklift | `FORKLIFT` | Warehouse / Loading Area | Medium |
| `FL-402` | Forklift | `FORKLIFT` | Raw Material Yard | Medium |
| `HV-501` | Package AC | `AIRCON` | Server Room | High |
| `HV-502` | Split AC | `AIRCON` | Admin Office | Low |
| `EP-601` | Main Electrical Panel | `PANEL` | Plant 1 / Electrical Room | High |
| `EP-602` | Lighting Panel | `PANEL` | Warehouse / Loading Area | Low |
| `PM-701` | Shrink Wrap Machine | `PACKER` | Packing Hall / Line 1 | High |
| `BL-801` | Steam Boiler | `BOILER` | Boiler House | High |

| Part | Name | For asset type |
|---|---|---|
| `SP-1001` | Mechanical seal | `PUMP` |
| `SP-1002` | Pump bearing | `PUMP` |
| `SP-1003` | Coupling | `PUMP` |
| `SP-2001` | Conveyor belt | `CONVEYOR` |
| `SP-2002` | Roller | `CONVEYOR` |
| `SP-2003` | Drive chain | `CONVEYOR` |
| `SP-2004` | Emergency stop button | `CONVEYOR` |
| `SP-3001` | V-belt | `COMPRESSOR` |
| `SP-3002` | Air filter | `COMPRESSOR` |
| `SP-3003` | Compressor oil can | `COMPRESSOR` |
| `SP-4001` | Forklift battery | `FORKLIFT` |
| `SP-4002` | Forklift tyre | `FORKLIFT` |
| `SP-4003` | Brake shoe set | `FORKLIFT` |
| `SP-4004` | Horn | `FORKLIFT` |
| `SP-4005` | Headlight | `FORKLIFT` |
| `SP-5001` | AC filter | `AIRCON` |
| `SP-5002` | Fan capacitor | `AIRCON` |
| `SP-6001` | MCB | `PANEL` |
| `SP-6002` | Contactor | `PANEL` |
| `SP-6003` | Indicator lamp | `PANEL` |
| `SP-7001` | Sealing heater | `PACKER` |
| `SP-7002` | Cutting blade | `PACKER` |
| `SP-7003` | Photo sensor | `PACKER` |
| `SP-8001` | Safety valve | `BOILER` |
| `SP-8002` | Water level glass | `BOILER` |
| `SP-8003` | Burner nozzle | `BOILER` |

| Open work order | Asset | Job type | Description |
|---|---|---|---|
| `WO-5001` | `PU-103` | `LEAK` | Shaft seal leaking water |
| `WO-5002` | `CV-202` | `BELT` | Belt torn at the joint |
| `WO-5003` | `HV-502` | `LOW-OUTPUT` | AC runs but does not cool the office |
| `WO-5004` | `FL-401` | `MECH-PART` | Brake is loose, truck stops late |
| `WO-5005` | `EP-601` | `INSPECT` | Yearly panel inspection |

`WO-5006` (`PU-101`, seal) and `WO-5007` (`CP-301`, oil and filter) are closed. The same problem on those assets is `new`.
