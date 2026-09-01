from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from database import db
from models.user import User
from Module2_EmployeeHealthData.services import get_employee_record
from Module4_RecommendationSystem.services import (
    WellnessPlan,
    get_content_based_recommendations,
    get_collaborative_recommendations,
    generate_qwen_ai_plan,
    sync_wellness_reminders,
)
from Module4_RecommendationSystem.models import (
    AuditEvent,
    ChallengeParticipant,
    ConsentRecord,
    NotificationPreference,
    WellnessChallenge,
    WellnessGoal,
    WellnessReminder,
)

module4_bp = Blueprint("module4", __name__, url_prefix="/personalized-recommendations")


@module4_bp.route("/")
@login_required
def index():
    employees = []
    selected_employee = None
    record = None
    content_recs = None
    collaborative_recs = None
    ai_plan = None
    reminders = []
    
    if current_user.role == "admin":
        employees = User.query.filter_by(role="employee").all()
        employee_id = request.args.get("employee_id")
        if employee_id:
            selected_employee = User.query.get(employee_id)
            if selected_employee:
                record = get_employee_record(selected_employee)
                if not record:
                    flash(f"Employee {selected_employee.full_name} does not have a health record logged yet.", "warning")
    else:
        # Regular employee
        record = get_employee_record(current_user)
        if not record:
            flash("Please log your health record first to access personalized recommendations.", "warning")
            return redirect(url_for("module2.add_record"))
            
    if record:
        content_recs = get_content_based_recommendations(record)
        collaborative_recs = get_collaborative_recommendations(record)
        reminders = sync_wellness_reminders(record)
        unread_reminders = [reminder for reminder in reminders if not reminder.is_read]
        daily_tip = unread_reminders[0].message if unread_reminders else "Stay consistent with your daily hydration, sleep, and movement goals."
        target_uid = selected_employee.id if selected_employee else current_user.id
        ai_plan = WellnessPlan.query.filter_by(user_id=target_uid).first()
    else:
        target_uid = current_user.id
        unread_reminders = []
        daily_tip = "Stay consistent with your daily hydration, sleep, and movement goals."
    
    return render_template(
        "modules/module4.html",
        employees=employees,
        selected_employee=selected_employee,
        selected_uid=target_uid,
        record=record,
        fitness_recs=content_recs["fitness"] if content_recs else [],
        diet_recs=content_recs["diet"] if content_recs else [],
        mental_recs=content_recs["mental_wellness"] if content_recs else [],
        yoga_recs=content_recs["yoga"] if content_recs else [],
        video_recs=content_recs["video_recommendations"] if content_recs else [],
        collaborative_recs=collaborative_recs if collaborative_recs else [],
        ai_plan=ai_plan,
        reminders=unread_reminders,
        unread_reminders=unread_reminders,
        daily_tip=daily_tip
    )


@module4_bp.route("/goals-profile")
@login_required
def goals_profile():
    employees = []
    selected_employee = None
    record = None

    if current_user.role == "admin":
        employees = User.query.filter_by(role="employee").all()
        employee_id = request.args.get("employee_id")
        if employee_id:
            selected_employee = User.query.get(employee_id)
            if selected_employee:
                record = get_employee_record(selected_employee)
                if not record:
                    flash(f"Employee {selected_employee.full_name} does not have a health record logged yet.", "warning")
        else:
            flash("Please select an employee to view their goals profile.", "warning")
    else:
        selected_employee = current_user
        record = get_employee_record(current_user)
        if not record:
            flash("Please log your health record first to access your goals profile.", "warning")
            return redirect(url_for("module2.add_record"))

    goals = WellnessGoal.query.filter_by(user_id=selected_employee.id, is_active=True).order_by(WellnessGoal.created_at.desc()).all() if selected_employee else []
    achievements = []
    if record:
        if record.wellness_score >= 80:
            achievements.append("Reached an excellent wellness score of 80 or higher")
        if record.daily_step_count and record.daily_step_count >= 4000:
            achievements.append("Reached the 4,000 daily step milestone")
        if record.daily_water_litres >= 2.5:
            achievements.append("Reached the daily hydration target")
        if record.sleep_hours >= 7.5:
            achievements.append("Reached the recommended sleep target")

    return render_template(
        "modules/goals_profile.html",
        employees=employees,
        selected_employee=selected_employee,
        record=record,
        goals=goals,
        achievements=achievements,
        current_user=current_user,
    )


@module4_bp.route("/goals", methods=["POST"])
@login_required
def create_goal():
    if current_user.role != "employee":
        flash("Only employees can create personal goals.", "warning")
        return redirect(url_for("module4.goals_profile"))

    try:
        target_value = float(request.form.get("target_value", "0"))
        current_value = float(request.form.get("current_value", "0"))
    except ValueError:
        flash("Goal values must be valid numbers.", "danger")
        return redirect(url_for("module4.goals_profile"))

    if not request.form.get("title", "").strip() or target_value <= 0 or current_value < 0:
        flash("Enter a title, a positive target, and a non-negative current value.", "danger")
        return redirect(url_for("module4.goals_profile"))

    goal = WellnessGoal(
        user_id=current_user.id,
        title=request.form["title"].strip(),
        metric=request.form.get("metric", "custom"),
        target_value=target_value,
        current_value=min(current_value, target_value),
        unit=request.form.get("unit", "").strip(),
    )
    db.session.add(goal)
    db.session.add(AuditEvent(user_id=current_user.id, action="goal_created", details=goal.title))
    db.session.commit()
    flash("Wellness goal created.", "success")
    return redirect(url_for("module4.goals_profile"))


@module4_bp.route("/goals/<int:goal_id>/progress", methods=["POST"])
@login_required
def update_goal_progress(goal_id):
    goal = WellnessGoal.query.get_or_404(goal_id)
    if goal.user_id != current_user.id:
        flash("You can only update your own goals.", "warning")
        return redirect(url_for("module4.goals_profile"))
    try:
        current_value = float(request.form.get("current_value", "0"))
    except ValueError:
        flash("Progress must be a valid number.", "danger")
        return redirect(url_for("module4.goals_profile"))
    if current_value < 0:
        flash("Progress cannot be negative.", "danger")
        return redirect(url_for("module4.goals_profile"))
    goal.current_value = min(current_value, goal.target_value)
    db.session.add(AuditEvent(user_id=current_user.id, action="goal_progress_updated", details=goal.title))
    db.session.commit()
    flash("Goal progress updated.", "success")
    return redirect(url_for("module4.goals_profile"))


@module4_bp.route("/engagement")
@login_required
def engagement():
    challenges = WellnessChallenge.query.filter_by(is_active=True).order_by(WellnessChallenge.created_at.desc()).all()
    participation = {item.challenge_id: item for item in ChallengeParticipant.query.filter_by(user_id=current_user.id).all()}
    preferences = NotificationPreference.query.filter_by(user_id=current_user.id).first()
    if preferences is None:
        preferences = NotificationPreference(user_id=current_user.id)
        db.session.add(preferences)
        db.session.commit()
    consents = {item.consent_type: item.granted for item in ConsentRecord.query.filter_by(user_id=current_user.id).all()}
    audit_events = []
    if current_user.role == "admin":
        audit_events = AuditEvent.query.order_by(AuditEvent.created_at.desc()).limit(100).all()
    return render_template(
        "modules/engagement.html",
        challenges=challenges,
        participation=participation,
        preferences=preferences,
        consents=consents,
        audit_events=audit_events,
    )


@module4_bp.route("/engagement/preferences", methods=["POST"])
@login_required
def update_preferences():
    preferences = NotificationPreference.query.filter_by(user_id=current_user.id).first()
    if preferences is None:
        preferences = NotificationPreference(user_id=current_user.id)
        db.session.add(preferences)
    preferences.reminders_enabled = bool(request.form.get("reminders_enabled"))
    preferences.email_enabled = bool(request.form.get("email_enabled"))
    preferences.weekly_digest = bool(request.form.get("weekly_digest"))
    db.session.add(AuditEvent(user_id=current_user.id, action="notification_preferences_updated"))
    db.session.commit()
    flash("Notification preferences updated.", "success")
    return redirect(url_for("module4.engagement"))


@module4_bp.route("/engagement/consent", methods=["POST"])
@login_required
def update_consent():
    consent_type = request.form.get("consent_type", "wellness_analysis")
    consent = ConsentRecord.query.filter_by(user_id=current_user.id, consent_type=consent_type).first()
    if consent is None:
        consent = ConsentRecord(user_id=current_user.id, consent_type=consent_type)
        db.session.add(consent)
    consent.granted = bool(request.form.get("granted"))
    db.session.add(AuditEvent(user_id=current_user.id, action="consent_updated", details=consent_type))
    db.session.commit()
    flash("Privacy consent updated.", "success")
    return redirect(url_for("module4.engagement"))


@module4_bp.route("/engagement/challenges", methods=["POST"])
@login_required
def create_challenge():
    if current_user.role != "admin":
        flash("Admin access required.", "warning")
        return redirect(url_for("module4.engagement"))
    try:
        target_value = float(request.form.get("target_value", "0"))
    except ValueError:
        target_value = 0
    if not request.form.get("title", "").strip() or target_value <= 0:
        flash("Challenge title and a positive target are required.", "danger")
        return redirect(url_for("module4.engagement"))
    challenge = WellnessChallenge(
        title=request.form["title"].strip(),
        description=request.form.get("description", "").strip(),
        metric=request.form.get("metric", "steps"),
        target_value=target_value,
        unit=request.form.get("unit", "").strip(),
    )
    db.session.add(challenge)
    db.session.add(AuditEvent(user_id=current_user.id, action="challenge_created", details=challenge.title))
    db.session.commit()
    flash("Wellness challenge created.", "success")
    return redirect(url_for("module4.engagement"))


@module4_bp.route("/engagement/challenges/<int:challenge_id>/join", methods=["POST"])
@login_required
def join_challenge(challenge_id):
    challenge = WellnessChallenge.query.get_or_404(challenge_id)
    participant = ChallengeParticipant.query.filter_by(challenge_id=challenge.id, user_id=current_user.id).first()
    if participant is None:
        participant = ChallengeParticipant(challenge_id=challenge.id, user_id=current_user.id)
        db.session.add(participant)
        db.session.add(AuditEvent(user_id=current_user.id, action="challenge_joined", details=challenge.title))
        db.session.commit()
    flash("You joined the wellness challenge.", "success")
    return redirect(url_for("module4.engagement"))


@module4_bp.route("/engagement/challenges/<int:challenge_id>/progress", methods=["POST"])
@login_required
def update_challenge_progress(challenge_id):
    participant = ChallengeParticipant.query.filter_by(challenge_id=challenge_id, user_id=current_user.id).first_or_404()
    try:
        participant.progress_value = max(0, min(float(request.form.get("progress_value", "0")), participant.challenge.target_value))
    except ValueError:
        flash("Challenge progress must be a valid number.", "danger")
        return redirect(url_for("module4.engagement"))
    db.session.add(AuditEvent(user_id=current_user.id, action="challenge_progress_updated", details=participant.challenge.title))
    db.session.commit()
    flash("Challenge progress updated.", "success")
    return redirect(url_for("module4.engagement"))


@module4_bp.route("/reminders/<int:reminder_id>/read", methods=["POST"])
@login_required
def mark_reminder_read(reminder_id):
    reminder = WellnessReminder.query.get_or_404(reminder_id)
    if reminder.user_id != current_user.id:
        flash("You can only update your own reminders.", "warning")
        return redirect(url_for("module4.index"))

    reminder.is_read = True
    db.session.commit()
    flash("Reminder marked as read.", "success")
    return redirect(url_for("module4.index"))


@module4_bp.route("/generate-ai", methods=["POST"])
@login_required
def generate_ai():
    employee_id = request.args.get("employee_id") or request.form.get("employee_id")
    
    if current_user.role == "admin":
        if not employee_id:
            flash("Please select an employee first.", "warning")
            return redirect(url_for("module4.index"))
        target_user = User.query.get(employee_id)
        if not target_user:
            flash("Selected employee not found.", "danger")
            return redirect(url_for("module4.index"))
    else:
        target_user = current_user
        
    record = get_employee_record(target_user)
    if not record:
        flash(f"Health record not found for {target_user.full_name}.", "warning")
        return redirect(url_for("module4.index"))
        
    # Generate plan
    plan_text = generate_qwen_ai_plan(record)
    
    # Save or update plan in DB
    existing = WellnessPlan.query.filter_by(user_id=target_user.id).first()
    if existing:
        existing.plan_text = plan_text
    else:
        new_plan = WellnessPlan(user_id=target_user.id, plan_text=plan_text)
        db.session.add(new_plan)
        
    db.session.commit()
    flash(f"Personalized Wellness Plan successfully generated for {target_user.full_name}!", "success")
    
    if current_user.role == "admin":
        return redirect(url_for("module4.index", employee_id=target_user.id))
    return redirect(url_for("module4.index"))
