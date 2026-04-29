from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, DateField, TimeField, SelectField, FloatField, IntegerField
from wtforms.validators import DataRequired, Length, Email, EqualTo, Optional, NumberRange
from datetime import datetime

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=1, max=64)])
    password = PasswordField('密码', validators=[DataRequired()])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')

class UserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=1, max=64)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    name = StringField('姓名', validators=[DataRequired(), Length(min=1, max=64)])
    phone = StringField('电话', validators=[Optional(), Length(max=20)])
    role = SelectField('角色', choices=[('lawyer', '律师'), ('admin', '管理员')], validators=[DataRequired()])
    password = PasswordField('密码', validators=[Optional(), Length(min=6)])
    confirm_password = PasswordField('确认密码', validators=[EqualTo('password')])
    submit = SubmitField('保存')

class ClientForm(FlaskForm):
    name = StringField('客户名称', validators=[DataRequired(), Length(min=1, max=100)])
    client_type = SelectField('客户类型', choices=[('individual', '个人'), ('company', '企业')], validators=[DataRequired()])
    id_card = StringField('身份证号/统一社会信用代码', validators=[Optional(), Length(max=20)])
    phone = StringField('电话', validators=[Optional(), Length(max=20)])
    email = StringField('邮箱', validators=[Optional(), Email()])
    address = StringField('地址', validators=[Optional(), Length(max=200)])
    contact_person = StringField('联系人', validators=[Optional(), Length(max=64)])
    contact_phone = StringField('联系电话', validators=[Optional(), Length(max=20)])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')

class CaseForm(FlaskForm):
    case_number = StringField('案件编号', validators=[DataRequired(), Length(min=1, max=50)])
    title = StringField('案件名称', validators=[DataRequired(), Length(min=1, max=200)])
    case_type = SelectField('案件类型', choices=[
        ('civil', '民事'), ('criminal', '刑事'), ('administrative', '行政'),
        ('commercial', '商事'), ('labor', '劳动'), ('intellectual', '知识产权'),
        ('family', '婚姻家庭'), ('inheritance', '继承'), ('other', '其他')
    ], validators=[DataRequired()])
    status = SelectField('案件状态', choices=[
        ('pending', '待处理'), ('processing', '处理中'), ('closed', '已结案'),
        ('suspended', '暂停'), ('appeal', '上诉中')
    ], validators=[DataRequired()])
    priority = SelectField('优先级', choices=[('low', '低'), ('normal', '正常'), ('high', '高'), ('urgent', '紧急')], validators=[DataRequired()])
    client_id = SelectField('客户', coerce=int, validators=[DataRequired()])
    assigned_lawyer_id = SelectField('负责律师', coerce=int, validators=[Optional()])
    court = StringField('法院', validators=[Optional(), Length(max=100)])
    judge = StringField('法官', validators=[Optional(), Length(max=64)])
    opposing_party = StringField('对方当事人', validators=[Optional(), Length(max=100)])
    opposing_lawyer = StringField('对方律师', validators=[Optional(), Length(max=100)])
    filing_date = DateField('立案日期', validators=[Optional()], format='%Y-%m-%d')
    next_hearing_date = DateField('下次开庭日期', validators=[Optional()], format='%Y-%m-%d')
    close_date = DateField('结案日期', validators=[Optional()], format='%Y-%m-%d')
    case_value = FloatField('案件标的额', validators=[Optional(), NumberRange(min=0)])
    description = TextAreaField('案件描述', validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')

class ContractForm(FlaskForm):
    contract_number = StringField('合同编号', validators=[DataRequired(), Length(min=1, max=50)])
    title = StringField('合同名称', validators=[DataRequired(), Length(min=1, max=200)])
    contract_type = SelectField('合同类型', choices=[
        ('retainer', '委托代理合同'), ('legal_advisor', '法律顾问合同'),
        ('consulting', '咨询合同'), ('other', '其他')
    ], validators=[DataRequired()])
    client_id = SelectField('客户', coerce=int, validators=[DataRequired()])
    case_id = SelectField('关联案件', coerce=int, validators=[Optional()])
    contract_amount = FloatField('合同金额', validators=[Optional(), NumberRange(min=0)])
    payment_method = SelectField('支付方式', choices=[
        ('lump_sum', '一次性付款'), ('installment', '分期付款'),
        ('success_fee', '风险代理'), ('other', '其他')
    ], validators=[Optional()])
    payment_terms = TextAreaField('付款条款', validators=[Optional()])
    start_date = DateField('开始日期', validators=[Optional()], format='%Y-%m-%d')
    end_date = DateField('结束日期', validators=[Optional()], format='%Y-%m-%d')
    sign_date = DateField('签订日期', validators=[Optional()], format='%Y-%m-%d')
    status = SelectField('合同状态', choices=[
        ('draft', '草稿'), ('pending', '待审批'), ('signed', '已签订'),
        ('active', '履行中'), ('expired', '已过期'), ('terminated', '已终止')
    ], validators=[DataRequired()])
    content = TextAreaField('合同内容', validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')

class ScheduleForm(FlaskForm):
    title = StringField('日程名称', validators=[DataRequired(), Length(min=1, max=200)])
    schedule_type = SelectField('日程类型', choices=[
        ('hearing', '开庭'), ('meeting', '会议'), ('consultation', '咨询'),
        ('deadline', '截止日期'), ('other', '其他')
    ], validators=[DataRequired()])
    case_id = SelectField('关联案件', coerce=int, validators=[Optional()])
    lawyer_id = SelectField('负责律师', coerce=int, validators=[Optional()])
    schedule_date = DateField('日期', validators=[DataRequired()], format='%Y-%m-%d')
    start_time = TimeField('开始时间', validators=[Optional()], format='%H:%M')
    end_time = TimeField('结束时间', validators=[Optional()], format='%H:%M')
    location = StringField('地点', validators=[Optional(), Length(max=200)])
    court_room = StringField('法庭', validators=[Optional(), Length(max=50)])
    judge = StringField('法官', validators=[Optional(), Length(max=64)])
    priority = SelectField('优先级', choices=[('low', '低'), ('normal', '正常'), ('high', '高'), ('urgent', '紧急')], validators=[DataRequired()])
    status = SelectField('状态', choices=[('pending', '待处理'), ('in_progress', '进行中'), ('completed', '已完成'), ('cancelled', '已取消')], validators=[DataRequired()])
    reminder_days_before = IntegerField('提前提醒天数', validators=[Optional(), NumberRange(min=0)])
    description = TextAreaField('描述', validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')

class FeeForm(FlaskForm):
    fee_number = StringField('费用编号', validators=[DataRequired(), Length(min=1, max=50)])
    description = StringField('费用描述', validators=[DataRequired(), Length(min=1, max=200)])
    fee_type = SelectField('费用类型', choices=[
        ('agency_fee', '代理费'), ('legal_advisor_fee', '法律顾问费'),
        ('consulting_fee', '咨询费'), ('travel_expense', '差旅费'),
        ('court_fee', '诉讼费'), ('other', '其他')
    ], validators=[DataRequired()])
    client_id = SelectField('客户', coerce=int, validators=[DataRequired()])
    case_id = SelectField('关联案件', coerce=int, validators=[Optional()])
    amount = FloatField('金额', validators=[DataRequired(), NumberRange(min=0)])
    tax_rate = FloatField('税率(%)', validators=[Optional(), NumberRange(min=0, max=100)])
    status = SelectField('状态', choices=[
        ('pending', '待收款'), ('partial', '部分收款'), ('paid', '已收款'),
        ('overdue', '逾期')
    ], validators=[DataRequired()])
    due_date = DateField('到期日期', validators=[Optional()], format='%Y-%m-%d')
    payment_method = SelectField('支付方式', choices=[
        ('cash', '现金'), ('bank_transfer', '银行转账'), ('check', '支票'),
        ('wechat', '微信'), ('alipay', '支付宝'), ('other', '其他')
    ], validators=[Optional()])
    invoice_number = StringField('发票编号', validators=[Optional(), Length(max=50)])
    invoice_date = DateField('开票日期', validators=[Optional()], format='%Y-%m-%d')
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')

class PaymentForm(FlaskForm):
    payment_number = StringField('付款编号', validators=[DataRequired(), Length(min=1, max=50)])
    amount = FloatField('金额', validators=[DataRequired(), NumberRange(min=0)])
    payment_date = DateField('付款日期', validators=[DataRequired()], format='%Y-%m-%d')
    payment_method = SelectField('支付方式', choices=[
        ('cash', '现金'), ('bank_transfer', '银行转账'), ('check', '支票'),
        ('wechat', '微信'), ('alipay', '支付宝'), ('other', '其他')
    ], validators=[DataRequired()])
    bank_name = StringField('开户银行', validators=[Optional(), Length(max=100)])
    bank_account = StringField('银行账号', validators=[Optional(), Length(max=50)])
    receipt_number = StringField('收据编号', validators=[Optional(), Length(max=50)])
    description = TextAreaField('描述', validators=[Optional()])
    notes = TextAreaField('备注', validators=[Optional()])
    submit = SubmitField('保存')
