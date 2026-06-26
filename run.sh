. venv/bin/activate

echo "virtualenv activated successfully"

export DEBUG=True
export DB_ENGINE=sqlite3
export PRODUCTION=False

echo "Environment Variables Added"

pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --no-input
python manage.py runserver


GS.IsPause = false
setInterval(function(){
        if(window.GameSetting!= undefined)
            {
                console.log("ann");
                window.GameSetting.ScoreIncreasePerSecond=10;
            }
        },4000)