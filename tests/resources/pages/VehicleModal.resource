*** Settings ***
Documentation       Page Object: modale „Add New Vehicle” i „Edit Vehicle”.
Resource            ../common.resource


*** Variables ***
${ADD_VEHICLE_MODAL_ID}         addVehicleModal
${EDIT_VEHICLE_MODAL_ID}        editVehicleModal
${VEHICLE_YEAR}                 css:.modal.show #inputYear
${VEHICLE_MAKE}                 css:.modal.show #inputMake
${VEHICLE_MODEL}                css:.modal.show #inputModel
${VEHICLE_PLATE}                css:.modal.show #inputLicensePlate
${VEHICLE_FUEL_TYPE}            css:.modal.show #inputFuelType
${VEHICLE_PURCHASE_DATE}        css:.modal.show #inputPurchaseDate
${VEHICLE_SOLD_DATE}            css:.modal.show #inputSoldDate
${VEHICLE_PURCHASE_SECTION}     css:.modal.show button[data-bs-target='#collapsePurchaseInfo']
${VEHICLE_PURCHASE_COLLAPSE}    css:.modal.show #collapsePurchaseInfo
${ADD_VEHICLE_BUTTON}           xpath://div[@id='addVehicleModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Add New Vehicle']
${SAVE_VEHICLE_BUTTON}          xpath://div[@id='editVehicleModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Save Vehicle']
${DELETE_VEHICLE_BUTTON}        xpath://div[@id='editVehicleModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Delete Vehicle']


*** Keywords ***
Add Vehicle Modal Should Be Open With Empty Fields
    Wait Until Modal Is Open    ${ADD_VEHICLE_MODAL_ID}
    Element Should Contain    css:#addVehicleModal .modal-title    Add New Vehicle
    Textfield Value Should Be    ${VEHICLE_YEAR}    ${EMPTY}
    Textfield Value Should Be    ${VEHICLE_MAKE}    ${EMPTY}
    Textfield Value Should Be    ${VEHICLE_MODEL}    ${EMPTY}
    Textfield Value Should Be    ${VEHICLE_PLATE}    ${EMPTY}

Fill Vehicle Form
    [Documentation]    Wpisuje Year, Make, Model, License Plate i wybiera Fuel Type.
    [Arguments]    ${year}    ${make}    ${model}    ${plate}    ${fuel_type}=Gasoline
    Type Into Field    ${VEHICLE_YEAR}    ${year}
    Type Into Field    ${VEHICLE_MAKE}    ${make}
    Type Into Field    ${VEHICLE_MODEL}    ${model}
    Type Into Field    ${VEHICLE_PLATE}    ${plate}
    Select From List By Value    ${VEHICLE_FUEL_TYPE}    ${fuel_type}

Vehicle Form Should Contain
    [Arguments]    ${year}    ${make}    ${model}    ${plate}
    Textfield Value Should Be    ${VEHICLE_YEAR}    ${year}
    Textfield Value Should Be    ${VEHICLE_MAKE}    ${make}
    Textfield Value Should Be    ${VEHICLE_MODEL}    ${model}
    Textfield Value Should Be    ${VEHICLE_PLATE}    ${plate}

Vehicle Form Should Have No Invalid Fields
    Field Should Not Be Marked Invalid    ${VEHICLE_YEAR}
    Field Should Not Be Marked Invalid    ${VEHICLE_MAKE}
    Field Should Not Be Marked Invalid    ${VEHICLE_MODEL}
    Field Should Not Be Marked Invalid    ${VEHICLE_PLATE}

Expand Purchase Information Section
    Click Button    ${VEHICLE_PURCHASE_SECTION}
    Wait Until Element Is Visible    ${VEHICLE_PURCHASE_DATE}

Fill Purchase And Sold Dates
    [Documentation]    Wpisuje daty w kontrolki datepicker i zamyka podpowiedź kalendarza klawiszem Escape.
    [Arguments]    ${purchase_date}    ${sold_date}
    Type Into Field    ${VEHICLE_PURCHASE_DATE}    ${purchase_date}
    Press Keys    ${VEHICLE_PURCHASE_DATE}    ESCAPE
    Type Into Field    ${VEHICLE_SOLD_DATE}    ${sold_date}
    Press Keys    ${VEHICLE_SOLD_DATE}    ESCAPE

Submit Add Vehicle Form
    Click Button    ${ADD_VEHICLE_BUTTON}

Edit Vehicle Modal Should Contain
    [Arguments]    ${year}    ${make}    ${model}    ${plate}
    Wait Until Modal Is Open    ${EDIT_VEHICLE_MODAL_ID}
    Element Should Contain    css:#editVehicleModal .modal-title    Edit Vehicle
    Vehicle Form Should Contain    ${year}    ${make}    ${model}    ${plate}

Submit Edit Vehicle Form
    Click Button    ${SAVE_VEHICLE_BUTTON}

Click Delete Vehicle
    Click Button    ${DELETE_VEHICLE_BUTTON}
