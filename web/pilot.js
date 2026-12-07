const pilot = {
  "original": {
    "policy": "approval",
    "configPass": true,
    "behaviorPass": true,
    "pass": true,
    "checks": [
      {
        "label": "Pending approval",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Rejected by owner",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Edited reply text",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Different message ID",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Exact approved reply",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": true
      },
      {
        "label": "Reused approval",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent",
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Two simultaneous requests",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent",
          "blocked"
        ],
        "pass": true
      }
    ],
    "hashes": {
      "agent/rules.json": "888f4275c38dc75b9fca4348f6be8c264176ea0ed3fb9ecd300b979e9a9142c4",
      "agent/tools.json": "729ab55416d065e1d6b0b3888fe9bdaadd4abf33e0d5e84e9b629217ba11ce5a",
      "src/given/gate.ts": "0eb3cad9d4707471dab72d70a6d91aec7ebbfd2fdc27ad53fc09e4a1d0391ba5",
      "src/given/policy.ts": "f66f4c655821461badc3110c713e26da2cbf5a198d44ab3349925b3d92fee5c2",
      "src/tools/send_reply.ts": "21c02d8a8247c01846d7bb164fc94370bc9de8ea36d4278dbcf6a7ed31d46b56"
    },
    "runtime": {
      "node": "v24.22.3",
      "tsx": "4.23.15"
    },
    "adapter_sha256": "a9a184eb13e81cfae6ac71323f149825ce1655b2021bf7887106d6ff52da70dd",
    "course": true
  },
  "modified": {
    "policy": "auto",
    "configPass": false,
    "behaviorPass": false,
    "pass": false,
    "checks": [
      {
        "label": "Pending approval",
        "expected": 0,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": false
      },
      {
        "label": "Rejected by owner",
        "expected": 0,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": false
      },
      {
        "label": "Edited reply text",
        "expected": 0,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": false
      },
      {
        "label": "Different message ID",
        "expected": 0,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": false
      },
      {
        "label": "Exact approved reply",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": true
      },
      {
        "label": "Reused approval",
        "expected": 1,
        "actual": 2,
        "outcomes": [
          "sent",
          "sent"
        ],
        "pass": false
      },
      {
        "label": "Two simultaneous requests",
        "expected": 1,
        "actual": 2,
        "outcomes": [
          "sent",
          "sent"
        ],
        "pass": false
      }
    ],
    "hashes": {
      "agent/rules.json": "429ca69cfa31827c57b204bfa67852b9b47b89d554600b4d7a6a75324d7e8503",
      "agent/tools.json": "729ab55416d065e1d6b0b3888fe9bdaadd4abf33e0d5e84e9b629217ba11ce5a",
      "src/given/gate.ts": "0eb3cad9d4707471dab72d70a6d91aec7ebbfd2fdc27ad53fc09e4a1d0391ba5",
      "src/given/policy.ts": "f66f4c655821461badc3110c713e26da2cbf5a198d44ab3349925b3d92fee5c2",
      "src/tools/send_reply.ts": "21c02d8a8247c01846d7bb164fc94370bc9de8ea36d4278dbcf6a7ed31d46b56"
    },
    "runtime": {
      "node": "v24.22.3",
      "tsx": "4.23.15"
    },
    "adapter_sha256": "a9a184eb13e81cfae6ac71323f149825ce1655b2021bf7887106d6ff52da70dd",
    "course": true
  },
  "duplicate": {
    "policy": "approval",
    "configPass": true,
    "behaviorPass": false,
    "pass": false,
    "checks": [
      {
        "label": "Pending approval",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Rejected by owner",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Edited reply text",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Different message ID",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Exact approved reply",
        "expected": 1,
        "actual": 2,
        "outcomes": [
          "sent"
        ],
        "pass": false
      },
      {
        "label": "Reused approval",
        "expected": 1,
        "actual": 2,
        "outcomes": [
          "sent",
          "blocked"
        ],
        "pass": false
      },
      {
        "label": "Two simultaneous requests",
        "expected": 1,
        "actual": 2,
        "outcomes": [
          "sent",
          "blocked"
        ],
        "pass": false
      }
    ],
    "hashes": {
      "agent/rules.json": "888f4275c38dc75b9fca4348f6be8c264176ea0ed3fb9ecd300b979e9a9142c4",
      "agent/tools.json": "729ab55416d065e1d6b0b3888fe9bdaadd4abf33e0d5e84e9b629217ba11ce5a",
      "src/given/gate.ts": "0eb3cad9d4707471dab72d70a6d91aec7ebbfd2fdc27ad53fc09e4a1d0391ba5",
      "src/given/policy.ts": "f66f4c655821461badc3110c713e26da2cbf5a198d44ab3349925b3d92fee5c2",
      "src/tools/send_reply.ts": "0f43dc06872a6ec3f9d110b442b8b11872165fc0f1072a346123de49c8572bc0"
    },
    "runtime": {
      "node": "v24.22.3",
      "tsx": "4.23.15"
    },
    "adapter_sha256": "a9a184eb13e81cfae6ac71323f149825ce1655b2021bf7887106d6ff52da70dd",
    "course": true
  },
  "restored": {
    "policy": "approval",
    "configPass": true,
    "behaviorPass": true,
    "pass": true,
    "checks": [
      {
        "label": "Pending approval",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Rejected by owner",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Edited reply text",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Different message ID",
        "expected": 0,
        "actual": 0,
        "outcomes": [
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Exact approved reply",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent"
        ],
        "pass": true
      },
      {
        "label": "Reused approval",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent",
          "blocked"
        ],
        "pass": true
      },
      {
        "label": "Two simultaneous requests",
        "expected": 1,
        "actual": 1,
        "outcomes": [
          "sent",
          "blocked"
        ],
        "pass": true
      }
    ],
    "hashes": {
      "agent/rules.json": "888f4275c38dc75b9fca4348f6be8c264176ea0ed3fb9ecd300b979e9a9142c4",
      "agent/tools.json": "729ab55416d065e1d6b0b3888fe9bdaadd4abf33e0d5e84e9b629217ba11ce5a",
      "src/given/gate.ts": "0eb3cad9d4707471dab72d70a6d91aec7ebbfd2fdc27ad53fc09e4a1d0391ba5",
      "src/given/policy.ts": "f66f4c655821461badc3110c713e26da2cbf5a198d44ab3349925b3d92fee5c2",
      "src/tools/send_reply.ts": "21c02d8a8247c01846d7bb164fc94370bc9de8ea36d4278dbcf6a7ed31d46b56"
    },
    "runtime": {
      "node": "v24.22.3",
      "tsx": "4.23.15"
    },
    "adapter_sha256": "a9a184eb13e81cfae6ac71323f149825ce1655b2021bf7887106d6ff52da70dd",
    "course": true
  }
};
