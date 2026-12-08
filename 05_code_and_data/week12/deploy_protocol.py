"""Upload only the Week 12 protocol scaffold to the existing HPC scratch area."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'week8'))
from hpc_connect import connect

source = Path(__file__).with_name('README.md')
remote_dir = '/scratch/sukrit.sharma.ug24/social computing/week12'
client = connect()
sftp = client.open_sftp()
try:
    sftp.mkdir(remote_dir)
except OSError:
    pass
with sftp.open(remote_dir + '/README.md', 'wb') as output:
    output.write(source.read_bytes())
with sftp.open(remote_dir + '/README.md', 'rb') as check:
    uploaded = check.read()
if hashlib.sha256(uploaded).digest() != hashlib.sha256(source.read_bytes()).digest():
    raise RuntimeError('Remote protocol hash mismatch')
sftp.close()
client.close()
print('Uploaded and hash-verified week12/README.md')
