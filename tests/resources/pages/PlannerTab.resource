*** Settings ***
Documentation       Page Object: zakładka „Planner” pojazdu (tablica Planned / Doing / Testing / Done),
...                 modal „Add New Plan Record”, menu kontekstowe „Move To” i okno „Mark Task as Done?”.
Resource            ../common.resource


*** Variables ***
${PLAN_MODAL_ID}                planRecordModal
${PLAN_ADD_BUTTON}              xpath://div[@id='plan-tab-pane']//button[normalize-space()='Add Plan Record']
${PLAN_DESCRIPTION}             css:#planRecordModal #planRecordDescription
${PLAN_COST}                    css:#planRecordModal #planRecordCost
${PLAN_TYPE}                    css:#planRecordModal #planRecordType
${PLAN_PRIORITY}                css:#planRecordModal #planRecordPriority
${PLAN_PROGRESS}                css:#planRecordModal #planRecordProgress
${PLAN_SAVE_BUTTON}             xpath://div[@id='planRecordModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Add New Plan Record']
${PLAN_CONTEXT_MENU}            css:#plan-tab-pane ul.table-context-menu
${PLAN_DONE_ODOMETER}           css:.swal2-popup #inputOdometer
&{SWIMLANE_COLUMNS}             Planned=backlog    Doing=inprogress    Testing=testing    Done=done
&{MOVE_MENU_CLASSES}            Planned=move-planned    Doing=move-doing    Testing=move-testing    Done=move-done


*** Keywords ***
Open Add Plan Record Modal
    Click Button    ${PLAN_ADD_BUTTON}
    Wait Until Modal Is Open    ${PLAN_MODAL_ID}
    Element Should Contain    css:#planRecordModal .modal-title    Add New Plan Record

Fill Plan Record Form
    [Documentation]    Type: ServiceRecord | RepairRecord | UpgradeRecord; Priority: Critical | Normal | Low;
    ...    Stage: Backlog (Planned) | InProgress (Doing) | Testing.
    [Arguments]    ${description}    ${cost}    ${type}=ServiceRecord    ${priority}=Normal    ${stage}=Backlog
    Type Into Field    ${PLAN_DESCRIPTION}    ${description}
    Type Into Field    ${PLAN_COST}    ${cost}
    Select From List By Value    ${PLAN_TYPE}    ${type}
    Select From List By Value    ${PLAN_PRIORITY}    ${priority}
    Select From List By Value    ${PLAN_PROGRESS}    ${stage}

Submit Plan Record Form
    Click Button    ${PLAN_SAVE_BUTTON}
    Wait Until Modal Is Closed    ${PLAN_MODAL_ID}

Get Task Card Locator
    [Arguments]    ${stage}    ${description}
    ${column}=    Get From Dictionary    ${SWIMLANE_COLUMNS}    ${stage}
    ${locator}=    Catenate    SEPARATOR=
    ...    xpath://div[@id='plan-tab-pane']
    ...    //div[contains(concat(' ', normalize-space(@class), ' '), ' swimlane ') and @data-column='${column}']
    ...    //div[contains(concat(' ', normalize-space(@class), ' '), ' taskCard ')]
    ...    [.//span[contains(@class,'taskCard-title') and normalize-space()='${description}']]
    RETURN    ${locator}

Task Card Should Be In Column
    [Arguments]    ${stage}    ${description}
    ${card}=    Get Task Card Locator    ${stage}    ${description}
    Wait Until Element Is Visible    ${card}

Move Task Card Using Context Menu
    [Documentation]    Menu kontekstowe zamiast drag and drop: HTML5 DnD nie jest obsługiwane przez ActionChains Selenium.
    [Arguments]    ${current_stage}    ${description}    ${target_stage}
    ${card}=    Get Task Card Locator    ${current_stage}    ${description}
    Wait Until Element Is Visible    ${card}
    Open Context Menu    ${card}
    Wait Until Element Is Visible    ${PLAN_CONTEXT_MENU}
    ${menu_class}=    Get From Dictionary    ${MOVE_MENU_CLASSES}    ${target_stage}
    Wait Until Element Is Visible    css:#plan-tab-pane ul.table-context-menu a.${menu_class}
    Click Element    css:#plan-tab-pane ul.table-context-menu a.${menu_class}

Mark Task As Done Dialog Should Be Open
    Wait Until Sweet Alert Is Open    Mark Task as Done?
    Element Should Be Visible    ${PLAN_DONE_ODOMETER}

Confirm Mark Task As Done
    [Arguments]    ${odometer}
    Type Into Field    ${PLAN_DONE_ODOMETER}    ${odometer}
    Confirm Sweet Alert

Task Card Should Not Be Draggable
    [Arguments]    ${stage}    ${description}
    ${card}=    Get Task Card Locator    ${stage}    ${description}
    Element Attribute Value Should Be    ${card}    draggable    false
