FROM policy-portin:batch-v1
USER root
RUN python -m pip install --no-cache-dir 'Flask>=3.1,<4' && python -c 'import flask, policyweave'
