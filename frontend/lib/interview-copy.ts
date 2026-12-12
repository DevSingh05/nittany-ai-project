// Generated from backend/app/ai/interview.py by backend/app/ai/interview_export.py.
// Do not edit by hand. Run `python -m app.ai.interview_export` from backend/ to refresh it.
// backend/tests/test_interview_flow.py fails when this file is out of date.

export const MAX_QUESTIONS = 12;

export const QUESTION_KIND = {
  "caregiver_of_disabled_person": "bool",
  "parent_of_child_under_14": "bool",
  "parent_of_child_under_18": "bool",
  "pregnant_or_postpartum": "bool",
  "pregnant": "bool",
  "medically_frail": "bool",
  "has_disability": "bool",
  "adl_limiting_disability": "bool",
  "blind_or_ssa_disabled": "bool",
  "disabling_mental_disorder": "bool",
  "in_sud_treatment": "bool",
  "va_total_disability": "bool",
  "homeless": "bool",
  "receives_disability_benefits": "bool",
  "domestic_violence_survivor": "bool",
  "expects_return_to_work_60_days": "bool",
  "enrolled_in_school": "bool",
  "school_enrollment_level": "level",
  "higher_education_student": "bool",
  "work_study": "work_study",
  "in_approved_ce_program": "bool",
  "ce_program": "program",
  "school_name": "text",
  "child_under_6": "bool",
  "child_6_to_11_without_care": "bool",
  "single_parent_child_under_12": "bool",
  "receiving_tanf": "bool",
  "meeting_tanf_work_rules": "bool",
  "receives_snap": "bool",
  "snap_time_limited": "bool",
  "meal_plan_meals_per_week": "number",
  "monthly_work_hours": "number",
  "monthly_earned_income": "number",
  "household_monthly_income": "number",
  "monthly_volunteer_hours": "number",
  "age": "number",
  "renewal_month": "month",
  "last_renewal_month": "month"
} as const;

export const QUESTION_POOL = {
  "caregiver_of_disabled_person": {
    "en": [
      "Think of a parent, partner or child. Do you take care of someone who is very sick or has a disability?",
      "Do you look after a family member who has a disability or a serious illness?"
    ],
    "es": [
      "¿Usted cuida a alguien que tiene una discapacidad o una enfermedad grave, como un padre, su pareja o un hijo?",
      "¿Cuida a un familiar que tiene una discapacidad o una enfermedad grave?"
    ]
  },
  "parent_of_child_under_14": {
    "en": [
      "Do you live with and care for a child who is 13 or younger?",
      "Is there a child 13 or younger who lives with you and who you take care of?"
    ],
    "es": [
      "¿Vive con un niño de 13 años o menos y lo cuida?",
      "¿Hay un niño de 13 años o menos que vive con usted y que usted cuida?"
    ]
  },
  "parent_of_child_under_18": {
    "en": [
      "Is there a child under 18 living in your home?",
      "Does a child under 18 live in your home?"
    ],
    "es": [
      "¿Vive algún niño menor de 18 años en su casa?",
      "¿Hay un menor de 18 años viviendo en su casa?"
    ]
  },
  "pregnant_or_postpartum": {
    "en": [
      "Are you pregnant, or did you have a baby in the last year?",
      "Are you expecting a baby, or did you have one in the past year?"
    ],
    "es": [
      "¿Está embarazada o tuvo un bebé en el último año?",
      "¿Espera un bebé o tuvo uno en el último año?"
    ]
  },
  "pregnant": {
    "en": [
      "Are you pregnant right now?",
      "Are you expecting a baby right now?"
    ],
    "es": [
      "¿Está embarazada ahora?",
      "¿Espera un bebé en este momento?"
    ]
  },
  "va_total_disability": {
    "en": [
      "Are you a veteran with a total (100%) disability rating from the VA?"
    ],
    "es": [
      "¿Es usted veterano/a con una calificación de discapacidad total (100%) del VA?"
    ]
  },
  "higher_education_student": {
    "en": [
      "Are you in college or a university at least half-time?",
      "Are you going to college or a university, at least half-time?"
    ],
    "es": [
      "¿Estudia en un colegio universitario o una universidad por lo menos medio tiempo?",
      "¿Va a un colegio universitario o una universidad, por lo menos medio tiempo?"
    ]
  },
  "work_study": {
    "en": [
      "Is your job a Work-Study job? That's a federal or state work-study job you get through financial aid.",
      "Is your job a Work-Study job, the kind you get through financial aid?"
    ],
    "es": [
      "¿Su trabajo es de Work-Study (estudio y trabajo)? Es un trabajo federal o estatal que se obtiene por la ayuda financiera.",
      "¿Su trabajo es de Work-Study, de los que se consiguen por la ayuda financiera?"
    ]
  },
  "in_approved_ce_program": {
    "en": [
      "Are you in a program like Act 101, TRIO, GEAR UP, ELECT, FosterEd or a Chafee grant at your school?"
    ],
    "es": [
      "¿Participa en un programa como Act 101, TRIO, GEAR UP, ELECT, FosterEd o una beca Chafee en su escuela?"
    ]
  },
  "ce_program": {
    "en": [
      "Which program is it? For example Act 101, TRIO Upward Bound, TRIO Student Support Services, TRIO McNair, Kessler Scholars, GEAR UP, ELECT, Adult Basic Education, a Chafee grant or FosterEd."
    ],
    "es": [
      "¿Qué programa es? Por ejemplo Act 101, TRIO Upward Bound, TRIO Student Support Services, TRIO McNair, Kessler Scholars, GEAR UP, ELECT, Educación Básica para Adultos, una beca Chafee o FosterEd."
    ]
  },
  "school_name": {
    "en": [
      "What is the full name of your school? Pennsylvania counts this program only at certain schools."
    ],
    "es": [
      "¿Cuál es el nombre completo de su escuela? Pennsylvania cuenta este programa solo en ciertas escuelas."
    ]
  },
  "homeless": {
    "en": [
      "Are you homeless right now? That includes living in a shelter or a car, or staying with family or friends for 90 days or less."
    ],
    "es": [
      "¿Está sin hogar ahora? Eso incluye vivir en un refugio o en un auto, o quedarse con familiares o amigos por 90 días o menos."
    ]
  },
  "domestic_violence_survivor": {
    "en": [
      "Does domestic violence, now or in the past, keep you from working? You do not have to answer."
    ],
    "es": [
      "¿La violencia doméstica, ahora o en el pasado, le impide trabajar? No tiene que responder."
    ]
  },
  "receives_disability_benefits": {
    "en": [
      "Do you get a disability benefit? These count: Social Security Disability. SSI. A VA disability rating of 10% or more. A disability pension from a job."
    ],
    "es": [
      "¿Recibe un beneficio por discapacidad? Cuentan estos: Seguro Social por Discapacidad. SSI. Una calificación del VA de 10% o más. Una pensión por discapacidad de un trabajo."
    ]
  },
  "expects_return_to_work_60_days": {
    "en": [
      "Did you work in the last six months, and do you expect to be back at work 20 hours a week or more within 60 days?"
    ],
    "es": [
      "¿Trabajó en los últimos seis meses y espera volver a trabajar 20 horas a la semana o más dentro de 60 días?"
    ]
  },
  "meeting_tanf_work_rules": {
    "en": [
      "Think of your TANF plan with the County Assistance Office. Are you meeting its work requirements?"
    ],
    "es": [
      "¿Está cumpliendo los requisitos de trabajo de TANF, los de su plan con la Oficina de Asistencia del Condado?"
    ]
  },
  "receives_snap": {
    "en": [
      "Do you get SNAP (food stamps) right now?"
    ],
    "es": [
      "¿Recibe SNAP (cupones de alimentos) ahora?"
    ]
  },
  "snap_time_limited": {
    "en": [
      "Did DHS tell you that you can only get SNAP for three months because of the work rule, and are you in those three months now?"
    ],
    "es": [
      "¿El DHS le dijo que solo puede recibir SNAP por tres meses debido a la regla de trabajo, y está en esos tres meses ahora?"
    ]
  },
  "household_monthly_income": {
    "en": [
      "About how much income does your whole household have in a month, before taxes? Count your pay and the pay of the people you file taxes with."
    ],
    "es": [
      "¿Más o menos cuánto ingreso tiene todo su hogar al mes, antes de impuestos? Cuente su pago y el de las personas con quienes declara impuestos."
    ]
  },
  "adl_limiting_disability": {
    "en": [
      "Think about getting dressed, bathing, eating or getting around. Does your disability make a daily task like these hard?"
    ],
    "es": [
      "¿Su discapacidad le hace difícil una tarea diaria? Por ejemplo vestirse, bañarse, comer o moverse."
    ]
  },
  "blind_or_ssa_disabled": {
    "en": [
      "Some people get SSI or Social Security Disability. That counts here. Are you blind, or has Social Security found you disabled?"
    ],
    "es": [
      "¿Es usted ciego o ciega, o el Seguro Social decidió que tiene una discapacidad? Recibir SSI o Seguro Social por Discapacidad cuenta aquí."
    ]
  },
  "disabling_mental_disorder": {
    "en": [
      "Do you have a mental health condition that is disabling for you?"
    ],
    "es": [
      "¿Tiene una condición de salud mental que le resulta incapacitante?"
    ]
  },
  "child_under_6": {
    "en": [
      "Is one of the children you care for younger than 6?"
    ],
    "es": [
      "¿Alguno de los niños que cuida tiene menos de 6 años?"
    ]
  },
  "child_6_to_11_without_care": {
    "en": [
      "Do you care for a child age 6 to 11 and can't find child care while you study or work?"
    ],
    "es": [
      "¿Cuida a un niño de 6 a 11 años y no encuentra quién lo cuide mientras estudia o trabaja?"
    ]
  },
  "single_parent_child_under_12": {
    "en": [
      "Are you a single parent caring for a child under 12?"
    ],
    "es": [
      "¿Es usted madre o padre soltero y cuida a un niño menor de 12 años?"
    ]
  },
  "receiving_tanf": {
    "en": [
      "Do you get TANF cash assistance?"
    ],
    "es": [
      "¿Recibe ayuda en efectivo de TANF?"
    ]
  },
  "meal_plan_meals_per_week": {
    "en": [
      "Do you have a college meal plan? If yes, about how many meals a week does it give you?"
    ],
    "es": [
      "¿Tiene un plan de comidas de la universidad? Si lo tiene, ¿más o menos cuántas comidas a la semana le da?"
    ]
  },
  "medically_frail": {
    "en": [
      "Do you have a health problem that makes it hard to do daily things, like work, get dressed or get around?",
      "Think about work, getting dressed or getting around. Does a health problem make daily things hard?"
    ],
    "es": [
      "¿Tiene algún problema de salud que le hace difícil hacer cosas diarias, como trabajar, vestirse o moverse?",
      "¿Algún problema de salud le dificulta las cosas de todos los días, como trabajar, vestirse o moverse?"
    ]
  },
  "has_disability": {
    "en": [
      "Has a doctor or an agency ever said you have a disability?",
      "Has a doctor or agency ever told you that you have a disability?"
    ],
    "es": [
      "¿Algún médico o agencia le ha dicho que usted tiene una discapacidad?",
      "¿Alguna vez un médico o una agencia le dijo que usted tiene una discapacidad?"
    ]
  },
  "in_sud_treatment": {
    "en": [
      "Are you in a treatment program for drug or alcohol use right now?",
      "Are you in a drug or alcohol treatment program at the moment?"
    ],
    "es": [
      "¿Está ahora en un programa de tratamiento por uso de drogas o alcohol?",
      "¿Está en un programa de tratamiento por drogas o alcohol en este momento?"
    ]
  },
  "enrolled_in_school": {
    "en": [
      "Are you going to school or college right now?",
      "Are you studying at a school or college at the moment?"
    ],
    "es": [
      "¿Va a la escuela o a la universidad ahora?",
      "¿Va a la escuela o a la universidad en este momento?"
    ]
  },
  "school_enrollment_level": {
    "en": [
      "Are you in school full-time, half-time, or less than half-time?",
      "Is that full-time, half-time, or less than half-time?"
    ],
    "es": [
      "¿Estudia tiempo completo, medio tiempo o menos de medio tiempo?",
      "¿Es tiempo completo, medio tiempo o menos de medio tiempo?"
    ]
  },
  "monthly_work_hours": {
    "en": [
      "About how many hours do you work in a month? Count all jobs and gig work.",
      "In a normal month, about how many hours do you work? Count every job and gig."
    ],
    "es": [
      "¿Más o menos cuántas horas trabaja al mes? Cuente todos sus trabajos.",
      "En un mes normal, ¿más o menos cuántas horas trabaja? Cuente todos sus trabajos."
    ]
  },
  "monthly_earned_income": {
    "en": [
      "About how much money do you earn from work in a month, before taxes?",
      "About how much do you make from work in a month, before taxes?"
    ],
    "es": [
      "¿Más o menos cuánto dinero gana al mes por su trabajo, antes de impuestos?",
      "¿Más o menos cuánto gana al mes de su trabajo, antes de impuestos?"
    ]
  },
  "monthly_volunteer_hours": {
    "en": [
      "About how many hours a month do you volunteer or do community service, if any?",
      "About how many hours a month of volunteer work do you do, if any?"
    ],
    "es": [
      "¿Más o menos cuántas horas al mes hace de trabajo voluntario o servicio comunitario?",
      "¿Cuántas horas al mes de trabajo voluntario hace, más o menos?"
    ]
  },
  "age": {
    "en": [
      "How old are you?",
      "What is your age?"
    ],
    "es": [
      "¿Cuántos años tiene?",
      "¿Qué edad tiene?"
    ]
  },
  "renewal_month": {
    "en": [
      "What month is your next Medicaid renewal due? You can find it on COMPASS or on your renewal letter."
    ],
    "es": [
      "¿En qué mes vence su próxima renovación de Medicaid? Puede verlo en COMPASS o en su carta de renovación."
    ]
  },
  "last_renewal_month": {
    "en": [
      "What month did you last renew your Medicaid?"
    ],
    "es": [
      "¿En qué mes renovó su Medicaid la última vez?"
    ]
  }
} as const;

export const DEMO_ORDER = [
  "age",
  "monthly_work_hours",
  "monthly_earned_income",
  "parent_of_child_under_14",
  "caregiver_of_disabled_person",
  "medically_frail",
  "in_sud_treatment",
  "has_disability",
  "enrolled_in_school",
  "school_enrollment_level",
  "pregnant_or_postpartum",
  "higher_education_student",
  "work_study",
  "parent_of_child_under_18",
  "pregnant",
  "in_approved_ce_program",
  "ce_program",
  "school_name",
  "child_under_6",
  "child_6_to_11_without_care",
  "single_parent_child_under_12",
  "household_monthly_income",
  "adl_limiting_disability",
  "blind_or_ssa_disabled",
  "disabling_mental_disorder",
  "homeless",
  "receives_disability_benefits",
  "receiving_tanf",
  "meeting_tanf_work_rules",
  "receives_snap",
  "snap_time_limited",
  "expects_return_to_work_60_days",
  "domestic_violence_survivor",
  "meal_plan_meals_per_week",
  "va_total_disability",
  "monthly_volunteer_hours"
] as const;

export const COPY = {
  "intro": {
    "en": "Hi! A few quick questions, one at a time. You can answer \"I do not know\".",
    "es": "¡Hola! Unas preguntas cortas, una a la vez. Puede responder \"No lo sé\"."
  },
  "done": {
    "en": "Thank you! That's everything I need for now. Next, we'll check your answers against the rules.",
    "es": "¡Gracias! Eso es todo por ahora. Ahora vamos a revisar sus respuestas con las reglas."
  },
  "doneUnknown": {
    "en": "Thank you! That's enough for a first check. Anything you did not know stays unknown, and we will not guess it. Next, we'll check your answers against the rules.",
    "es": "¡Gracias! Con eso basta para una primera revisión. Lo que no sabía queda como desconocido y no lo adivinaremos. Ahora vamos a revisar sus respuestas con las reglas."
  },
  "acks": {
    "en": [
      "Thanks.",
      "Got it.",
      "Okay, thank you."
    ],
    "es": [
      "Gracias.",
      "Entendido.",
      "Bien, gracias."
    ]
  },
  "notedHours": {
    "en": "Thanks, I noted {v} hours a month.",
    "es": "Gracias, anoté {v} horas al mes."
  },
  "notedMoney": {
    "en": "Thanks, I noted ${v} a month.",
    "es": "Gracias, anoté ${v} al mes."
  },
  "yes": {
    "en": "Yes",
    "es": "Sí"
  },
  "no": {
    "en": "No",
    "es": "No"
  },
  "unknown": {
    "en": "I do not know",
    "es": "No lo sé"
  },
  "levels": {
    "en": [
      "Full-time",
      "Half-time",
      "Less than half-time"
    ],
    "es": [
      "Tiempo completo",
      "Medio tiempo",
      "Menos de medio tiempo"
    ]
  }
} as const;
