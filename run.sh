
set -e

echo "=== Insurance Dataset Explorer Setup ==="
echo

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi


echo "Activating virtual environment..."
source .venv/bin/activate


echo "Installing dependencies from requirements.txt..."
pip install -r requirements.txt

echo
echo "Starting Streamlit app on http://localhost:8501..."
echo "Press Ctrl+C to stop the server."
echo

streamlit run streamlit_insurance_app.py --server.port 8501
