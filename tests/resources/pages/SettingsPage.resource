*** Settings ***
Documentation       Page Object: widok „Settings” (/Home/Index?tab=settings), sekcja „Admin” i okno „Setup Credentials”.
Resource            ../common.resource


*** Variables ***
${SETTINGS_ADMIN_NAV}           css:#settings-tab-pane a[data-page-nav='4']
${SETTINGS_ENABLE_AUTH}         css:#settings-tab-pane #enableAuth
${SETUP_USERNAME}               css:.swal2-popup #authUsername
${SETUP_PASSWORD}               css:.swal2-popup #authPassword
${SETUP_PASSWORD_CONFIRM}       css:.swal2-popup #authPasswordVerify


*** Keywords ***
Open Settings Admin Section
    [Arguments]    ${base_url}=${BASE_URL}
    Go To    ${base_url}/Home/Index?tab=settings
    Wait Until Element Is Visible    ${SETTINGS_ADMIN_NAV}
    Wait For Ajax To Finish
    Click Element    ${SETTINGS_ADMIN_NAV}
    Wait Until Element Is Visible    ${SETTINGS_ENABLE_AUTH}

Enable Authentication Switch Should Be Off
    Checkbox Should Not Be Selected    ${SETTINGS_ENABLE_AUTH}

Turn On Enable Authentication Switch
    Click Element    ${SETTINGS_ENABLE_AUTH}

Setup Credentials Dialog Should Be Open
    Wait Until Sweet Alert Is Open    Setup Credentials
    Element Should Be Visible    ${SETUP_USERNAME}
    Element Should Be Visible    ${SETUP_PASSWORD}
    Element Should Be Visible    ${SETUP_PASSWORD_CONFIRM}

Fill Setup Credentials
    [Arguments]    ${username}    ${password}    ${password_confirmation}
    Type Into Field    ${SETUP_USERNAME}    ${username}
    Type Into Field    ${SETUP_PASSWORD}    ${password}
    Type Into Field    ${SETUP_PASSWORD_CONFIRM}    ${password_confirmation}

Click Setup
    Confirm Sweet Alert
