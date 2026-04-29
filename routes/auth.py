from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User
from routes import LoginForm, UserForm
from datetime import datetime

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash('登录成功！', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index'))
        else:
            flash('用户名或密码错误！', 'danger')
    
    return render_template('auth/login.html', form=form, title='登录')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录。', 'info')
    return redirect(url_for('auth.login'))

@auth.route('/register', methods=['GET', 'POST'])
@login_required
def register():
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('main.index'))
    
    form = UserForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user:
            flash('用户名已存在！', 'danger')
            return render_template('auth/register.html', form=form, title='添加用户')
        
        existing_email = User.query.filter_by(email=form.email.data).first()
        if existing_email:
            flash('邮箱已被注册！', 'danger')
            return render_template('auth/register.html', form=form, title='添加用户')
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            name=form.name.data,
            phone=form.phone.data,
            role=form.role.data
        )
        user.set_password(form.password.data)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('用户创建成功！', 'success')
            return redirect(url_for('auth.user_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'创建用户失败: {str(e)}', 'danger')
    
    return render_template('auth/register.html', form=form, title='添加用户')

@auth.route('/users')
@login_required
def user_list():
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('main.index'))
    
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('auth/user_list.html', users=users, title='用户管理')

@auth.route('/user/<int:id>', methods=['GET', 'POST'])
@login_required
def user_edit(id):
    if not current_user.is_admin() and current_user.id != id:
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(id)
    form = UserForm(obj=user)
    
    if form.validate_on_submit():
        if form.username.data != user.username:
            existing_user = User.query.filter_by(username=form.username.data).first()
            if existing_user:
                flash('用户名已存在！', 'danger')
                return render_template('auth/user_edit.html', form=form, user=user, title='编辑用户')
        
        if form.email.data != user.email:
            existing_email = User.query.filter_by(email=form.email.data).first()
            if existing_email:
                flash('邮箱已被注册！', 'danger')
                return render_template('auth/user_edit.html', form=form, user=user, title='编辑用户')
        
        user.username = form.username.data
        user.email = form.email.data
        user.name = form.name.data
        user.phone = form.phone.data
        
        if current_user.is_admin():
            user.role = form.role.data
        
        if form.password.data:
            user.set_password(form.password.data)
        
        try:
            db.session.commit()
            flash('用户信息更新成功！', 'success')
            if current_user.is_admin():
                return redirect(url_for('auth.user_list'))
            else:
                return redirect(url_for('main.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新用户失败: {str(e)}', 'danger')
    
    return render_template('auth/user_edit.html', form=form, user=user, title='编辑用户')

@auth.route('/user/<int:id>/delete', methods=['POST'])
@login_required
def user_delete(id):
    if not current_user.is_admin():
        flash('您没有权限执行此操作。', 'danger')
        return redirect(url_for('main.index'))
    
    if current_user.id == id:
        flash('您不能删除自己的账户！', 'danger')
        return redirect(url_for('auth.user_list'))
    
    user = User.query.get_or_404(id)
    
    try:
        db.session.delete(user)
        db.session.commit()
        flash('用户删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除用户失败: {str(e)}', 'danger')
    
    return redirect(url_for('auth.user_list'))
