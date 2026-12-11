"""Plain-language wording for the address lookup and the request letter, in English and Spanish.

Sources named in the next steps were read on 2026-12-11 (HTTP 200, page text read):
  EPA, Basic Information about Lead in Drinking Water, and EPA, Protect Your Tap: A Quick Check for Lead.
The utility link is the dataset's own portal page, whose description names the City of Norfolk Department of
Utilities. The dataset does not name any other utility page.
The Spanish text is a MACHINE-DRAFTED translation that a native speaker has not reviewed.
Nothing here says water is safe or unsafe. It says what the record says and what it does not say.
"""
from __future__ import annotations

LANGS = ("en", "es")
TRANSLATION_NOTICE = {
    "en": None,
    "es": "Este texto en español es una traducción redactada por máquina y debe ser revisada por una persona "
          "hispanohablante nativa antes de usarse de forma oficial. This Spanish text is a machine-drafted "
          "translation that a native speaker has not yet reviewed.",
}

SIDE = {
    "en": {"lead": "lead", "galvanized_requiring_replacement": "galvanized steel that needs replacing",
           "non_lead": "not lead", "unknown": "not known"},
    "es": {"lead": "plomo", "galvanized_requiring_replacement": "acero galvanizado que necesita reemplazo",
           "non_lead": "no es de plomo", "unknown": "no se conoce"},
}
CLASS_PHRASE = {
    "en": {"lead": "lead", "galvanized_requiring_replacement": "galvanized steel that needs replacing",
           "non_lead": "not lead", "unknown": "not known"},
    "es": {"lead": "plomo", "galvanized_requiring_replacement": "acero galvanizado que necesita reemplazo",
           "non_lead": "no es de plomo", "unknown": "material desconocido"},
}
LABEL = {
    "en": {"lead": "Lead", "galvanized_requiring_replacement": "Galvanized, needs replacing",
           "non_lead": "Recorded as not lead", "unknown": "Material not known"},
    "es": {"lead": "Plomo", "galvanized_requiring_replacement": "Galvanizado, necesita reemplazo",
           "non_lead": "Registrado como no plomo", "unknown": "Material no conocido"},
}
TIER_LABEL = {
    "en": {"tier_1_inspect_first": "Inspect first", "tier_2_inspect_soon": "Inspect soon",
           "tier_3_standard_monitoring": "Standard monitoring"},
    "es": {"tier_1_inspect_first": "Inspeccionar primero", "tier_2_inspect_soon": "Inspeccionar pronto",
           "tier_3_standard_monitoring": "Monitoreo estándar"},
}

FIRST = {
    "en": "The record for this address lists the public side of the service line as {pub} and the private side as {priv}, "
          "so the overall classification for this address is {cls}.",
    "es": "El registro de esta dirección indica que el lado público de la línea de servicio es {pub} y el lado privado "
          "es {priv}, por lo que la clasificación general de esta dirección es {cls}.",
}
SECOND = {
    "en": {
        "lead": "A lead pipe can add lead to tap water, and this record does not tell you whether or how much lead is in "
                "your water, so ask the utility what happens next and consider a test by a certified lab.",
        "galvanized_requiring_replacement": "This kind of pipe is on the list of pipes to replace, and this record does not "
                "tell you what is in your tap water, so ask the utility what happens next and consider a test by a certified lab.",
        "unknown": "The record does not say whether the pipe is lead and does not tell you what is in your tap water, "
                "so ask the utility to confirm the material.",
        "non_lead": "Records can be wrong{basis}, and this record says nothing about the plumbing inside your home or "
                "about what is in your tap water.",
    },
    "es": {
        "lead": "Una tubería de plomo puede agregar plomo al agua del grifo, y este registro no dice si hay plomo en su agua "
                "ni cuánto, por lo que pregunte a la empresa de agua qué sigue y considere una prueba en un laboratorio certificado.",
        "galvanized_requiring_replacement": "Este tipo de tubería está en la lista de tuberías que deben reemplazarse, y este "
                "registro no dice qué hay en el agua de su grifo, por lo que pregunte a la empresa de agua qué sigue y considere "
                "una prueba en un laboratorio certificado.",
        "unknown": "El registro no dice si la tubería es de plomo ni qué hay en el agua de su grifo, por lo que pida a la "
                "empresa de agua que confirme el material.",
        "non_lead": "Los registros pueden tener errores{basis}, y este registro no dice nada sobre las tuberías dentro de su "
                "casa ni sobre lo que hay en el agua de su grifo.",
    },
}
PREDICTED = {"en": ", and part of this record is a computer estimate and not an inspection",
             "es": ", y parte de este registro es una estimación por computadora y no una inspección"}

NEXT_STEPS = {
    "contact": {
        "en": "Ask the water utility to confirm the material of the service line on both the public and the private side, "
              "and to share the inventory record for your address.",
        "es": "Pida a la empresa de agua que confirme el material de la línea de servicio en el lado público y en el lado "
              "privado, y que le comparta el registro del inventario de su dirección.",
        "source": "dataset"},
    "test": {
        "en": "Testing is the only sure way to know how much lead is in your tap water. Ask your state or local drinking "
              "water authority for a list of certified labs.",
        "es": "Una prueba es la única manera segura de saber cuánto plomo hay en el agua de su grifo. Pida a la autoridad "
              "estatal o local de agua potable una lista de laboratorios certificados.",
        "source": "epa_basic"},
    "check_pipes": {
        "en": "EPA has a step by step guide to check the pipes that bring water into your home.",
        "es": "EPA tiene una guía paso a paso para revisar las tuberías que llevan el agua a su casa.",
        "source": "epa_protect"},
    "reduce": {
        "en": "If you are concerned, EPA lists steps such as using a filter certified to remove lead, cleaning the faucet "
              "screen (aerator) and using only cold water for drinking and cooking.",
        "es": "Si le preocupa, EPA indica pasos como usar un filtro certificado para eliminar plomo, limpiar la malla del "
              "grifo (aireador) y usar solo agua fría para beber y cocinar.",
        "source": "epa_basic"},
    "ccr": {
        "en": "Ask your utility for its latest Consumer Confidence Report, the yearly water quality report.",
        "es": "Pida a su empresa de agua su último Informe de Confianza del Consumidor, el informe anual de calidad del agua.",
        "source": "epa_basic"},
}
EPA_SOURCES = {
    "epa_basic": "https://www.epa.gov/ground-water-and-drinking-water/basic-information-about-lead-drinking-water",
    "epa_protect": "https://www.epa.gov/ground-water-and-drinking-water/protect-your-tap-quick-check-lead",
}
STEPS_BY_CLASS = {
    "lead": ["contact", "test", "reduce", "ccr"],
    "galvanized_requiring_replacement": ["contact", "test", "reduce", "ccr"],
    "unknown": ["contact", "check_pipes", "test", "ccr"],
    "non_lead": ["contact", "check_pipes", "test"],
}

LETTER = {
    "en": {
        "subject": "Request to confirm my service line material and share the inventory record",
        "greeting_named": "Dear {utility},", "greeting": "Dear Water Utility,",
        "intro_owner": "I am the owner of the property at {address}.",
        "intro_renter": "I rent the home at {address}.",
        "ask": "I am writing to ask you to confirm in writing the material of the water service line that serves this address, "
               "on the public side (the part owned by the utility) and on the private side (the part owned by the property owner).",
        "cite": "I understand that the Lead and Copper Rule Improvements require water systems to prepare a service line "
                "inventory that covers all lines regardless of who owns them ({cites}).",
        "record": "Please also share the inventory record for this address, including how each side was classified "
                  "(for example by inspection, by installation records or by a predictive model) and the date of that record.",
        "renter_extra": "I am sending a copy of this request to my landlord, and I would be grateful if my landlord also shares "
                        "anything they know about the pipes serving this home.",
        "next": "If the material of either side is lead, galvanized steel that needs replacing, or not known, please tell me "
                "what the next steps are and when to expect them.",
        "thanks": "Thank you for your help. I look forward to your reply.",
        "closing": "Sincerely,", "signature": "[Your name]", "contact": "[Your phone or email]",
    },
    "es": {
        "subject": "Solicitud para confirmar el material de mi línea de servicio y compartir el registro del inventario",
        "greeting_named": "Estimado equipo de {utility}:", "greeting": "Estimado equipo de la empresa de agua:",
        "intro_owner": "Soy propietario o propietaria de la vivienda en {address}.",
        "intro_renter": "Soy inquilino o inquilina de la vivienda en {address}.",
        "ask": "Les escribo para pedirles que confirmen por escrito el material de la línea de servicio de agua que abastece esta "
               "dirección, tanto en el lado público (la parte que pertenece a la empresa de agua) como en el lado "
               "privado (la parte que pertenece al propietario del inmueble).",
        "cite": "Entiendo que las Mejoras a la Norma de Plomo y Cobre (Lead and Copper Rule Improvements) exigen que los "
                "sistemas de agua preparen un inventario de líneas de servicio que abarque todas las líneas, sin importar de "
                "quién sean ({cites}).",
        "record": "Les pido también que compartan el registro del inventario de esta dirección, incluyendo cómo se clasificó "
                  "cada lado (por ejemplo por inspección, por registros de instalación o por un modelo predictivo) y la fecha "
                  "de ese registro.",
        "renter_extra": "Estoy enviando una copia de esta solicitud a mi arrendador, y le agradecería que también comparta lo "
                        "que sepa sobre las tuberías que abastecen esta vivienda.",
        "next": "Si el material de alguno de los lados es plomo, acero galvanizado que necesita reemplazo o no se conoce, les "
                "pido que me indiquen los siguientes pasos y cuándo puedo esperarlos.",
        "thanks": "Gracias por su ayuda. Quedo atento o atenta a su respuesta.",
        "closing": "Atentamente,", "signature": "[Su nombre]", "contact": "[Su teléfono o correo]",
    },
}

