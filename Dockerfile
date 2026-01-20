# 1. Use a base image that supports Playwright on Lambda
FROM public.ecr.aws/lambda/python:3.9

# 2. Install Python dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}
RUN pip install -r requirements.txt --target "${LAMBDA_TASK_ROOT}"

# 3. Install Playwright and Chromium
# We set a specific location for browsers so Lambda can find them
ENV PLAYWRIGHT_BROWSERS_PATH=${LAMBDA_TASK_ROOT}/pw-browsers
RUN python3 -m playwright install chromium

# 4. Copy your code
COPY app/ ${LAMBDA_TASK_ROOT}/app/
COPY main.py ${LAMBDA_TASK_ROOT}

# 5. Run the handler
CMD [ "main.handler" ]