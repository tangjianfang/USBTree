# USBTree iteration log

Round log for [usbtree-iterate](../skills/usbtree-iterate/SKILL.md). This is not the [evolve log](evolve-log.md). That driver was terminated on 2026-09-10 and its pointer is void.

One row per round: findings, what verification kept or dropped, what shipped, the verified 40-character HEAD, the live short SHA, and the time in Asia/Shanghai. Do not put a driver script here.

| Round | Date (Asia/Shanghai) | Findings and decisions | Shipped | Verified HEAD | Live short SHA |
|---|---|---|---|---|---|
| 1 | 2026-11-30 | The request was to add communication protocols used on embodied robots. Checked: the site only had 78/09 on the USB boundary. There was no body for EtherCAT, CAN/CANopen, ROS 2, TSN, or Modbus. Camera-link rates, the paid CiA 402 clause numbers, and the 802.1AS default sync interval could not be checked against a public text, so they are marked to be verified and no number was invented. Audio courses were not touched. The evolve driver stays retired. No deploy. | Six articles under `72-枝干-具身机器人协议/` plus `i18n/en/` twins; sidebar topic, map, coverage, and 14 graph entities with 10 edges; the to-be-verified badge anchor is the visible heading text | a1aae95d6dbbea188e50d083d264a9d1021dcf70 | |
