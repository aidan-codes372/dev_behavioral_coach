3 Endpoints to test:

# 1. CREATE JOB
curl -X POST "http://127.0.0.1:8000/upload?user_id=test-user-1"

# 2. GET REPORT STATUS
curl "http://127.0.0.1:8000/report/PASTE_JOB_ID_HERE"

# 3. GET HISTORY
curl "http://127.0.0.1:8000/history/test-user-1"

Quick test sequence:
# Create job and save job_id
JOB=$(curl -s -X POST "http://127.0.0.1:8000/upload?user_id=my-user" | python -m json.tool | grep job_id | head -1 | cut -d'"' -f4)
echo "Job ID: $JOB"

# Check report (should be "processing")
curl -s "http://127.0.0.1:8000/report/$JOB" | python -m json.tool

# Check history
curl -s "http://127.0.0.1:8000/history/my-user" | python -m json.tool

yt-dlp -x --audio-format wav "https://www.youtube.com/watch?v=sa41eWwM7iI"