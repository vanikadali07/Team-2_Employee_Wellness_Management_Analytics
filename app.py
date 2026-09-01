from flask import Flask
from flask_login import LoginManager

from config import Config
from database import bcrypt, db
from models.user import User

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    from Module1_Authentication.routes import auth_bp
    from Module2_EmployeeHealthData.routes import module2_bp
    from Module3_WellnessRiskPrediction.routes import module3_bp
    from Module4_RecommendationSystem.routes import module4_bp
    from Module5_MentalHealthAnalytics.routes import module5_bp
    from Module6_DashboardAnalytics.routes import module6_bp
    from Module7_AIChatbot.routes import module7_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(module2_bp)
    app.register_blueprint(module3_bp)
    app.register_blueprint(module4_blueprint if 'module4_blueprint' in locals() else module4_bp)
    app.register_blueprint(module5_bp)
    app.register_blueprint(module6_bp)
    app.register_blueprint(module7_bp)

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
