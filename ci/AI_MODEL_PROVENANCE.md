# AI model release gates

Candidates (not bundled or enabled):
- Qualcomm MobileFaceNet: https://huggingface.co/qualcomm/MobileFaceNet — published Apache-2.0 model card, 112x112 RGB, 128 embedding. Verify exact exported artifact license, tensor layout, normalization, alignment and SHA-256 before inclusion.
- Real-ESRGAN: https://github.com/xinntao/Real-ESRGAN — candidate restoration/super-resolution. Verify exact checkpoint redistribution terms and mobile conversion parity before inclusion.
- GFPGAN and InsightFace restricted checkpoints: do not bundle without explicit redistribution clearance.

Release requirements: pinned artifact and checksum; retain notices; test actual inference on Android; calibrate face similarity on consented test data; no cloud upload; restoration must save a new copy; measure memory and latency. Do not expose placeholder models as working features.
