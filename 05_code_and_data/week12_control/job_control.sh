#!/bin/bash
# Week 12 length-matched control arm, billed to the faculty allocation.
#   sbatch week12_control/job_control.sh   -> week12_control/runs/control_<jobid>
#SBATCH --job-name=week12-control
#SBATCH --account=rajesh.sharma
#SBATCH --qos=faculty
#SBATCH --partition=rtx
#SBATCH --gres=gpu:2g.48gb:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --signal=B:USR1@120
#SBATCH --output="/scratch/sukrit.sharma.ug24/social computing/logs/%x-%j.out"
#SBATCH --error="/scratch/sukrit.sharma.ug24/social computing/logs/%x-%j.err"

set -euo pipefail
PROJECT='/scratch/sukrit.sharma.ug24/social computing'
cd "$PROJECT"
OUT="week12_control/runs/control_${SLURM_JOB_ID}"
BACKUP="/home/sukrit.sharma.ug24/social_computing_week12_results/job_${SLURM_JOB_ID}"
mkdir -p "$BACKUP" logs

backup_results() {
  [ -d "$OUT" ] && cp -a "$OUT" "$BACKUP/" || true
  cp -a logs/*"$SLURM_JOB_ID"* "$BACKUP/" 2>/dev/null || true
}
trap backup_results EXIT USR1 TERM

export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export HF_HOME="$PROJECT/model_cache" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
source /home/sukrit.sharma.ug24/envs/week8-epistemic/bin/activate

nvidia-smi -L
python -c 'import torch; assert torch.cuda.is_available(); print("torch", torch.__version__, torch.cuda.get_device_name(0))'
python -B -m unittest discover -s week12_control -p 'test_control.py' -v

python -B week12_control/run_control.py prepare --out "$OUT"
python -B week12_control/run_control.py run --out "$OUT"
echo "Results: $PROJECT/$OUT"
